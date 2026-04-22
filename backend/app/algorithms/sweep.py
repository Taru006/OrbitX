"""
Sweep Line Collision Detection Algorithm
=========================================
Detects potential collisions between LEO satellites by sweeping a time axis
and checking proximity only between neighboring satellites.

Algorithm Overview:
-------------------
Instead of naively checking all O(n²) pairs at every timestep, we:

  1. **Discretize time** into small steps (Δt) over the simulation window.
  2. At each time step, **project** all satellites onto the X-axis (or sort by X).
  3. Use a **sliding window** on the sorted X positions to limit comparisons:
     only pairs within `threshold` km in the X dimension can possibly be within
     `threshold` km in 3D — this prunes long-range pairs early.
  4. For remaining candidate pairs, compute full 3D distance.
  5. **Track state transitions**: when a pair enters/exits the danger zone,
     record a collision interval [t_start, t_end].

Time Complexity:
  - Sorting n satellites per step: O(n log n)
  - Sliding window comparisons: O(n + k) where k = nearby pairs (usually << n²)
  - Total over T steps: O(T * n log n)

  For T = 1000 steps, n = 1000 sats: ~10M ops vs O(n²*T) = 1 billion ops.

Space Complexity: O(n) active pairs + O(m) collision events
"""

from __future__ import annotations
import math
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, field

from app.algorithms.orbit import Satellite, distance_3d, get_position_3d


@dataclass
class CollisionEvent:
    """Represents a detected potential collision between two satellites."""
    satellite_a: str          # Satellite ID
    satellite_b: str          # Satellite ID
    start_time: float         # seconds from epoch
    end_time: float           # seconds from epoch
    min_distance: float       # minimum observed distance (km) in interval
    min_distance_time: float  # time at which minimum distance occurs
    priority: int = 1         # inherited from higher-priority satellite


def _pair_key(id_a: str, id_b: str) -> Tuple[str, str]:
    """Canonical pair key (sorted, so (A,B) == (B,A))."""
    return (min(id_a, id_b), max(id_a, id_b))


class SweepLineDetector:
    """
    Time-axis sweep line collision detector.

    Usage:
        detector = SweepLineDetector(satellites, threshold_km=50.0)
        events = detector.run(t_start=0, t_end=86400, time_step=60)
    """

    def __init__(
        self,
        satellites: List[Satellite],
        threshold_km: float = 50.0,
    ):
        """
        Args:
            satellites:    List of Satellite objects
            threshold_km:  Danger zone radius in km
        """
        self.satellites = satellites
        self.threshold = threshold_km
        self.sat_map: Dict[str, Satellite] = {s.satellite_id: s for s in satellites}

    def run(
        self,
        t_start: float = 0.0,
        t_end: float = 86400.0,   # 24 hours in seconds
        time_step: float = 30.0,  # seconds (30s gives good resolution for LEO)
    ) -> List[CollisionEvent]:
        """
        Run the sweep line algorithm over [t_start, t_end].

        Returns a deduplicated list of CollisionEvent objects.
        Events that span multiple timesteps are merged into single intervals.

        Algorithm:
          For each time step t:
            1. Compute 3D position for each satellite
            2. Sort satellites by their X coordinate (separating axis)
            3. Slide a window: for satellite i, compare with j while |X_i - X_j| < threshold
            4. For qualifying pairs, compute full 3D distance
            5. Update "active collision" state machine

        Time Complexity: O(T * n log n) where T = (t_end-t_start)/time_step
        """
        n = len(self.satellites)
        if n < 2:
            return []

        # State: tracks active (ongoing) collisions
        # Key: pair_key, Value: (start_time, min_dist, min_dist_time)
        active: Dict[Tuple[str, str], Tuple[float, float, float]] = {}

        # Completed collision events
        events: List[CollisionEvent] = []

        t = t_start
        while t <= t_end:
            # Step 1: Compute positions once per satellite (O(n))
            positions: List[Tuple[str, float, float, float]] = []
            for sat in self.satellites:
                x, y, z = get_position_3d(sat, t)
                positions.append((sat.satellite_id, x, y, z))

            # Step 2: Sort by X coordinate — O(n log n)
            positions.sort(key=lambda p: p[1])

            # Step 3: Sliding window on sorted X positions — O(n + k)
            current_pairs: Set[Tuple[str, str]] = set()
            i = 0
            while i < n:
                j = i + 1
                # Expand window while X difference < threshold
                while j < n and (positions[j][1] - positions[i][1]) < self.threshold:
                    id_a, xa, ya, za = positions[i]
                    id_b, xb, yb, zb = positions[j]

                    # Step 4: Full 3D distance check — O(1)
                    dist = math.sqrt(
                        (xa - xb) ** 2 + (ya - yb) ** 2 + (za - zb) ** 2
                    )

                    if dist < self.threshold:
                        key = _pair_key(id_a, id_b)
                        current_pairs.add(key)

                        if key not in active:
                            # New collision interval starting
                            active[key] = (t, dist, t)
                        else:
                            # Update minimum distance
                            start, min_d, min_t = active[key]
                            if dist < min_d:
                                active[key] = (start, dist, t)
                    j += 1
                i += 1

            # Step 5: Identify pairs that just ended (were active, now safe)
            ended = set(active.keys()) - current_pairs
            for key in ended:
                start, min_d, min_t = active.pop(key)
                event = self._build_event(key, start, t - time_step, min_d, min_t)
                events.append(event)

            t += time_step

        # Close any still-active collisions at end of window
        for key, (start, min_d, min_t) in active.items():
            event = self._build_event(key, start, t_end, min_d, min_t)
            events.append(event)

        return events

    def _build_event(
        self,
        key: Tuple[str, str],
        start: float,
        end: float,
        min_d: float,
        min_t: float,
    ) -> CollisionEvent:
        """Construct a CollisionEvent from raw data."""
        id_a, id_b = key
        sat_a = self.sat_map.get(id_a)
        sat_b = self.sat_map.get(id_b)
        priority = min(
            sat_a.params.priority if sat_a else 99,
            sat_b.params.priority if sat_b else 99,
        )
        return CollisionEvent(
            satellite_a=id_a,
            satellite_b=id_b,
            start_time=start,
            end_time=end,
            min_distance=min_d,
            min_distance_time=min_t,
            priority=priority,
        )
