"""
Unit Tests — Greedy Interval Scheduler
========================================
Tests for correctness and optimality of the greedy scheduling algorithm.
"""

import pytest
from app.algorithms.sweep import CollisionEvent
from app.algorithms.scheduler import GreedyScheduler, ManoeuvreSlot


def _make_event(sat_a: str, sat_b: str, start: float, end: float, priority: int = 1) -> CollisionEvent:
    return CollisionEvent(
        satellite_a=sat_a,
        satellite_b=sat_b,
        start_time=start,
        end_time=end,
        min_distance=30.0,
        min_distance_time=(start + end) / 2,
        priority=priority,
    )


class TestGreedyScheduler:

    def test_empty_input(self):
        """Empty event list returns empty schedule."""
        sched = GreedyScheduler([])
        plan = sched.schedule()
        assert plan == []

    def test_single_event(self):
        """Single event is always scheduled."""
        ev = _make_event("A", "B", 0, 100)
        sched = GreedyScheduler([ev])
        plan = sched.schedule()
        assert len(plan) == 1
        assert isinstance(plan[0], ManoeuvreSlot)

    def test_non_overlapping_all_scheduled(self):
        """All non-overlapping events are scheduled."""
        events = [
            _make_event("A", "B", 0, 100),
            _make_event("C", "D", 101, 200),
            _make_event("E", "F", 201, 300),
        ]
        sched = GreedyScheduler(events)
        plan = sched.schedule()
        assert len(plan) == 3

    def test_fully_overlapping_one_scheduled(self):
        """All same-time events — only one can be scheduled."""
        events = [
            _make_event("A", "B", 0, 100),
            _make_event("C", "D", 0, 100),
            _make_event("E", "F", 0, 100),
        ]
        sched = GreedyScheduler(events)
        plan = sched.schedule()
        assert len(plan) == 1

    def test_greedy_selects_earliest_finish(self):
        """Greedy picks the event with earliest end_time to maximize total scheduled."""
        # Classic counter-example: one long interval vs two short ones
        events = [
            _make_event("A", "B", 0, 200),   # long — blocks [0,200]
            _make_event("C", "D", 0, 90),    # shorter — finishes first
            _make_event("E", "F", 100, 200), # follows short one
        ]
        sched = GreedyScheduler(events)
        plan = sched.schedule()
        # Optimal is 2 (C-D then E-F), not 1 (A-B)
        assert len(plan) == 2

    def test_schedule_no_overlap_in_result(self):
        """Verify no two scheduled manoeuvres overlap in time."""
        import random
        rng = random.Random(99)
        events = [
            _make_event(f"A{i}", f"B{i}", rng.uniform(0, 900), rng.uniform(100, 1000))
            for i in range(50)
        ]
        # Fix: ensure start < end
        for ev in events:
            if ev.start_time >= ev.end_time:
                ev.end_time = ev.start_time + 10
        sched = GreedyScheduler(events)
        plan = sched.schedule()

        # Check no two scheduled slots overlap
        for i in range(len(plan)):
            for j in range(i + 1, len(plan)):
                a, b = plan[i], plan[j]
                overlap = a.start_time < b.end_time and b.start_time < a.end_time
                assert not overlap, f"Overlap between {a.manoeuvre_id} and {b.manoeuvre_id}"

    def test_unresolved_events_tracked(self):
        """Unresolved (conflicting) events are tracked."""
        events = [
            _make_event("A", "B", 0, 200),
            _make_event("C", "D", 50, 150),  # overlaps with first
        ]
        sched = GreedyScheduler(events)
        sched.schedule()
        unresolved = sched.get_unresolved()
        assert len(unresolved) == 1

    def test_statistics_resolution_rate(self):
        """Statistics correctly compute resolution rate."""
        events = [
            _make_event("A", "B", 0, 50),
            _make_event("C", "D", 60, 110),
            _make_event("E", "F", 30, 80),  # conflicts with first two
        ]
        sched = GreedyScheduler(events)
        sched.schedule()
        stats = sched.get_statistics()
        assert stats["total_collisions"] == 3
        assert 0.0 <= stats["resolution_rate"] <= 1.0

    def test_manoeuvre_ids_unique(self):
        """All manoeuvre IDs in the schedule are unique."""
        events = [_make_event(f"A{i}", f"B{i}", i * 100, i * 100 + 50) for i in range(10)]
        sched = GreedyScheduler(events)
        plan = sched.schedule()
        ids = [s.manoeuvre_id for s in plan]
        assert len(ids) == len(set(ids))

    def test_fuel_cost_positive(self):
        """All manoeuvres have positive fuel cost."""
        events = [_make_event(f"A{i}", f"B{i}", i * 100, i * 100 + 60) for i in range(5)]
        sched = GreedyScheduler(events)
        plan = sched.schedule()
        for slot in plan:
            assert slot.fuel_cost > 0

    def test_priority_ordering(self):
        """High priority (1) events are preferred when finish times tie."""
        events = [
            _make_event("HP1", "HP2", 0, 100, priority=1),
            _make_event("LP1", "LP2", 0, 100, priority=5),
        ]
        sched = GreedyScheduler(events)
        plan = sched.schedule()
        assert len(plan) == 1
        # The scheduled one should have priority 1 (high priority scheduled first)
        assert plan[0].priority == 1
