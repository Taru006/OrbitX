"""
Greedy Interval Scheduling Engine
===================================
Resolves overlapping collision intervals by scheduling optimal avoidance manoeuvres.

Algorithm: Earliest Deadline First (EDF) / Earliest Finish Time Greedy
-----------------------------------------------------------------------
Given a set of collision intervals, we want to select the maximum number of
non-overlapping manoeuvre slots such that no two scheduled manoeuvres conflict.

This is the classic "Activity Selection Problem" solved optimally by greedy:

  1. Sort all collision events by end_time (ascending)            — O(n log n)
  2. Initialize last_end = -∞
  3. For each event in sorted order:
       if event.start_time >= last_end:
           → Schedule this manoeuvre (it doesn't conflict)
           → Update last_end = event.end_time
       else:
           → Skip (conflicts with already-scheduled manoeuvre)

Proof of Optimality:
  The greedy choice of "earliest finishing" is locally and globally optimal
  for maximizing the number of non-overlapping intervals (Exchange Argument).

Fuel Cost Heuristic:
  Δv (delta-v) estimate α |Δt| where Δt = time_slot duration.
  Fuel consumed ∝ Δv (basic Tsiolkovsky approximation).

Priority Integration:
  When sorting, secondary key is satellite priority (lower value = higher priority).
  High-priority satellites get their manoeuvres scheduled first.

Time Complexity:  O(n log n) for sort + O(n) for scan = O(n log n) total
Space Complexity: O(n)
"""

from __future__ import annotations

import uuid
import math
from dataclasses import dataclass, field
from typing import List, Optional

from app.algorithms.sweep import CollisionEvent
from app.algorithms.interval_tree import IntervalTree, Interval


# Base Δv cost per second of manoeuvre duration (km/s per second — heuristic)
DELTA_V_PER_SECOND: float = 0.001


@dataclass
class ManoeuvreSlot:
    """A scheduled avoidance manoeuvre assigned to a satellite."""
    manoeuvre_id: str
    satellite_id: str
    start_time: float          # seconds from epoch
    end_time: float            # seconds from epoch
    priority: int              # satellite priority level
    fuel_cost: float           # estimated fuel units consumed
    collision_event_id: str    # which collision this resolves
    status: str = "SCHEDULED"  # SCHEDULED | EXECUTING | COMPLETE


def _compute_fuel_cost(start: float, end: float, priority: int) -> float:
    """
    Estimate fuel cost for a manoeuvre.

    Heuristic:
      - Duration-based: longer manoeuvres cost more
      - Priority modifier: high-priority sats use more conservative (costly) manoeuvres
      - Returns fuel units 0–100 scale
    """
    duration = end - start
    base_cost = duration * DELTA_V_PER_SECOND
    # Priority 1 = high-priority → uses more fuel (larger safety margin)
    priority_factor = 1.0 + (1.0 / max(priority, 1)) * 0.5
    return min(base_cost * priority_factor, 100.0)


class GreedyScheduler:
    """
    Greedy interval scheduling engine for avoidance manoeuvre assignment.

    Usage:
        scheduler = GreedyScheduler(collision_events)
        plan = scheduler.schedule()
        unresolved = scheduler.get_unresolved()
    """

    def __init__(self, collision_events: List[CollisionEvent]):
        self.events = collision_events
        self._scheduled: List[ManoeuvreSlot] = []
        self._unresolved: List[CollisionEvent] = []
        self._interval_tree = IntervalTree()

    def schedule(self) -> List[ManoeuvreSlot]:
        """
        Run the greedy scheduling algorithm.

        Returns a list of ManoeuvreSlots — each is a non-overlapping
        avoidance manoeuvre. Maximizes the number resolved.

        Algorithm steps:
          1. Sort by (end_time, priority) so high-priority ties resolved first
          2. Greedy scan: select event if it doesn't overlap last scheduled
          3. For each selected event, create a ManoeuvreSlot and insert into tree
          4. Register unresolved events

        Time Complexity: O(n log n)
        """
        if not self.events:
            return []

        # Step 1: Sort by end_time ASC; break ties by priority ASC (1 = highest)
        sorted_events = sorted(
            self.events,
            key=lambda e: (e.end_time, e.priority)
        )

        last_end: float = float('-inf')
        self._scheduled = []
        self._unresolved = []

        # Step 2: Greedy scan
        for event in sorted_events:
            # Check for overlap with last scheduled slot
            if event.start_time >= last_end:
                # No overlap → schedule this manoeuvre
                slot = self._create_slot(event)
                self._scheduled.append(slot)

                # Insert into interval tree for future overlap queries
                self._interval_tree.insert(Interval(
                    low=slot.start_time,
                    high=slot.end_time,
                    data=slot,
                ))

                last_end = event.end_time
            else:
                # Conflict with already-scheduled manoeuvre
                self._unresolved.append(event)

        return self._scheduled

    def get_unresolved(self) -> List[CollisionEvent]:
        """Return collision events that could not be scheduled (due to conflicts)."""
        return self._unresolved

    def query_manoeuvres_in_window(self, t_start: float, t_end: float) -> List[ManoeuvreSlot]:
        """
        Query all scheduled manoeuvres that overlap a given time window.
        Uses the interval tree for O(log n + k) lookup.
        """
        query = Interval(low=t_start, high=t_end)
        results = self._interval_tree.query_overlapping(query)
        return [r.data for r in results if isinstance(r.data, ManoeuvreSlot)]

    def get_statistics(self) -> dict:
        """Return scheduling statistics."""
        total = len(self.events)
        scheduled = len(self._scheduled)
        total_fuel = sum(s.fuel_cost for s in self._scheduled)
        return {
            "total_collisions": total,
            "manoeuvres_scheduled": scheduled,
            "unresolved_collisions": len(self._unresolved),
            "resolution_rate": scheduled / total if total > 0 else 0.0,
            "total_fuel_cost": round(total_fuel, 4),
            "average_fuel_per_manoeuvre": round(total_fuel / scheduled, 4) if scheduled > 0 else 0.0,
        }

    def _create_slot(self, event: CollisionEvent) -> ManoeuvreSlot:
        """Build a ManoeuvreSlot from a CollisionEvent."""
        # Choose the satellite to manoeuvre: lower priority number = higher importance
        sat_id = (
            event.satellite_a
            if self._get_priority(event.satellite_a) <= self._get_priority(event.satellite_b)
            else event.satellite_b
        )

        fuel = _compute_fuel_cost(event.start_time, event.end_time, event.priority)
        event_id = f"{event.satellite_a}_{event.satellite_b}_{event.start_time:.0f}"

        return ManoeuvreSlot(
            manoeuvre_id=f"MNV-{uuid.uuid4().hex[:8].upper()}",
            satellite_id=sat_id,
            start_time=event.start_time,
            end_time=event.end_time,
            priority=event.priority,
            fuel_cost=round(fuel, 4),
            collision_event_id=event_id,
        )

    def _get_priority(self, sat_id: str) -> int:
        """Extract priority for a satellite from the event list."""
        for ev in self.events:
            if ev.satellite_a == sat_id or ev.satellite_b == sat_id:
                return ev.priority
        return 99
