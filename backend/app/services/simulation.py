"""
Simulation Service
==================
Orchestrates the full simulation pipeline:
  orbit → sweep line → interval tree → greedy scheduler
"""

from __future__ import annotations
import math
import random
from typing import List, Optional

from app.algorithms.orbit import (
    Satellite, OrbitalParams,
    get_position_3d, generate_orbit_path, orbital_period,
)
from app.algorithms.sweep import SweepLineDetector, CollisionEvent
from app.algorithms.interval_tree import IntervalTree, Interval
from app.algorithms.scheduler import GreedyScheduler, ManoeuvreSlot
from app.models import (
    SatelliteModel, SimulationRequest, SimulationResponse,
    CollisionEventResponse, ManoeuvreSlotResponse, ScheduleStatistics,
)

# ─── Satellite generation ─────────────────────────────────────────────────────

# Pre-defined colors for satellite visualization
SATELLITE_COLORS = [
    "#00e5ff", "#ff6d00", "#76ff03", "#e040fb", "#ffea00",
    "#ff1744", "#00e676", "#448aff", "#ff9100", "#f50057",
]


def _model_to_domain(model: SatelliteModel) -> Satellite:
    """Convert Pydantic SatelliteModel to domain Satellite object."""
    p = model.params
    return Satellite(
        satellite_id=model.satellite_id,
        name=model.name,
        color=model.color,
        params=OrbitalParams(
            semi_major_axis=p.semi_major_axis,
            eccentricity=p.eccentricity,
            inclination=p.inclination,
            raan=p.raan,
            arg_perigee=p.arg_perigee,
            mean_anomaly_0=p.mean_anomaly_0,
            priority=p.priority,
            fuel=p.fuel,
        ),
    )


def generate_random_satellites(n: int, seed: int = 42) -> List[Satellite]:
    """
    Generate N random LEO satellites for simulation.
    Uses a fixed seed for reproducibility.

    Orbital parameter ranges:
      - semi_major_axis: 6700–8000 km (LEO: 200–2000 km altitude)
      - eccentricity: 0.0–0.15 (mostly circular LEO)
      - inclination: 0–98 degrees (Sun-synchronous ≈ 98°)
    """
    rng = random.Random(seed)
    satellites = []
    for i in range(n):
        sat_id = f"SAT-{i+1:04d}"
        params = OrbitalParams(
            semi_major_axis=rng.uniform(6700, 8000),
            eccentricity=rng.uniform(0.0, 0.15),
            inclination=rng.uniform(0, 98),
            raan=rng.uniform(0, 360),
            arg_perigee=rng.uniform(0, 360),
            mean_anomaly_0=rng.uniform(0, 360),
            priority=rng.randint(1, 5),
            fuel=rng.uniform(20, 100),
        )
        satellites.append(Satellite(
            satellite_id=sat_id,
            name=f"Satellite {i+1}",
            color=SATELLITE_COLORS[i % len(SATELLITE_COLORS)],
            params=params,
        ))
    return satellites


# ─── Main simulation pipeline ─────────────────────────────────────────────────

class SimulationService:
    """
    Orchestrates:
      1. Sweep line collision detection
      2. Interval tree storage of collision intervals
      3. Greedy scheduler for manoeuvre planning
    """

    def __init__(self):
        self._last_collisions: List[CollisionEvent] = []
        self._last_schedule: List[ManoeuvreSlot] = []
        self._last_satellites: List[Satellite] = []
        self._interval_tree = IntervalTree()
        self._last_stats: Optional[dict] = None

    def run_simulation(self, request: SimulationRequest) -> SimulationResponse:
        """
        Full simulation pipeline from request to response.

        Steps:
          1. Convert models → domain objects
          2. Run sweep line detection
          3. Load collision intervals into interval tree
          4. Run greedy scheduler
          5. Build response with orbit paths
        """
        # Step 1: Convert input
        satellites = [_model_to_domain(m) for m in request.satellites]
        self._last_satellites = satellites

        # Step 2: Sweep line collision detection
        detector = SweepLineDetector(satellites, threshold_km=request.threshold_km)
        collisions = detector.run(
            t_start=request.t_start,
            t_end=request.t_end,
            time_step=request.time_step,
        )
        self._last_collisions = collisions

        # Step 3: Build interval tree from collision events
        self._interval_tree = IntervalTree()
        for ev in collisions:
            self._interval_tree.insert(Interval(
                low=ev.start_time,
                high=ev.end_time,
                data=ev,
            ))

        # Step 4: Greedy scheduling
        scheduler = GreedyScheduler(collisions)
        schedule = scheduler.schedule()
        self._last_schedule = schedule
        self._last_stats = scheduler.get_statistics()

        # Step 5: Build orbit paths (sampled, not full resolution for bandwidth)
        orbit_paths = {}
        for sat in satellites:
            pts = generate_orbit_path(sat, num_points=120)
            orbit_paths[sat.satellite_id] = [[p[0], p[1], p[2]] for p in pts]

        # Convert to response models
        collision_responses = [
            CollisionEventResponse(
                satellite_a=ev.satellite_a,
                satellite_b=ev.satellite_b,
                start_time=ev.start_time,
                end_time=ev.end_time,
                min_distance=round(ev.min_distance, 3),
                min_distance_time=ev.min_distance_time,
                priority=ev.priority,
            ) for ev in collisions
        ]

        schedule_responses = [
            ManoeuvreSlotResponse(
                manoeuvre_id=sl.manoeuvre_id,
                satellite_id=sl.satellite_id,
                start_time=sl.start_time,
                end_time=sl.end_time,
                priority=sl.priority,
                fuel_cost=sl.fuel_cost,
                collision_event_id=sl.collision_event_id,
                status=sl.status,
            ) for sl in schedule
        ]

        stats = ScheduleStatistics(**self._last_stats)
        window_hours = (request.t_end - request.t_start) / 3600.0

        return SimulationResponse(
            status="OK",
            satellite_count=len(satellites),
            simulation_window_hours=round(window_hours, 2),
            collisions=collision_responses,
            schedule=schedule_responses,
            statistics=stats,
            orbit_paths=orbit_paths,
        )

    def get_current_positions(self, t: float) -> dict:
        """
        Return current 3D positions of all satellites at time t.
        Used for WebSocket streaming.
        """
        positions = {}
        for sat in self._last_satellites:
            x, y, z = get_position_3d(sat, t)
            positions[sat.satellite_id] = {"x": round(x, 2), "y": round(y, 2), "z": round(z, 2)}
        return positions

    def get_active_collisions_at(self, t: float) -> List[str]:
        """
        Return pair keys of collisions that are active at time t.
        Uses interval tree for O(log n + k) query.
        """
        query = Interval(low=t, high=t)
        overlapping = self._interval_tree.query_overlapping(query)
        result = []
        for iv in overlapping:
            ev = iv.data
            if isinstance(ev, CollisionEvent):
                result.append(f"{ev.satellite_a}_{ev.satellite_b}")
        return result


# Singleton instance
_simulation_service = SimulationService()


def get_simulation_service() -> SimulationService:
    return _simulation_service
