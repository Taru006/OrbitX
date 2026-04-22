"""
Pydantic Data Models
====================
Shared data models for API request/response validation.
"""

from __future__ import annotations
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field


class OrbitalParamsModel(BaseModel):
    semi_major_axis: float = Field(..., ge=6600, le=42000, description="km — LEO to GEO range")
    eccentricity: float = Field(..., ge=0.0, lt=1.0, description="0=circular, <1=elliptical")
    inclination: float = Field(..., ge=0.0, le=180.0, description="degrees")
    raan: float = Field(default=0.0, ge=0.0, lt=360.0, description="degrees")
    arg_perigee: float = Field(default=0.0, ge=0.0, lt=360.0, description="degrees")
    mean_anomaly_0: float = Field(default=0.0, ge=0.0, lt=360.0, description="degrees at t=0")
    priority: int = Field(default=1, ge=1, le=10, description="1=highest priority")
    fuel: float = Field(default=100.0, ge=0.0, le=100.0, description="fuel units remaining")


class SatelliteModel(BaseModel):
    satellite_id: str
    name: str
    params: OrbitalParamsModel
    color: str = "#00e5ff"


class SimulationRequest(BaseModel):
    satellites: List[SatelliteModel]
    t_start: float = Field(default=0.0, description="Start time (seconds from epoch)")
    t_end: float = Field(default=86400.0, description="End time (seconds from epoch) — default 24h")
    time_step: float = Field(default=30.0, description="Time step for sweep (seconds)")
    threshold_km: float = Field(default=50.0, description="Collision danger zone radius (km)")


class CollisionEventResponse(BaseModel):
    satellite_a: str
    satellite_b: str
    start_time: float
    end_time: float
    min_distance: float
    min_distance_time: float
    priority: int


class ManoeuvreSlotResponse(BaseModel):
    manoeuvre_id: str
    satellite_id: str
    start_time: float
    end_time: float
    priority: int
    fuel_cost: float
    collision_event_id: str
    status: str


class ScheduleStatistics(BaseModel):
    total_collisions: int
    manoeuvres_scheduled: int
    unresolved_collisions: int
    resolution_rate: float
    total_fuel_cost: float
    average_fuel_per_manoeuvre: float


class SimulationResponse(BaseModel):
    status: str
    satellite_count: int
    simulation_window_hours: float
    collisions: List[CollisionEventResponse]
    schedule: List[ManoeuvreSlotResponse]
    statistics: ScheduleStatistics
    orbit_paths: Optional[dict] = None   # id → list of [x, y, z] points


class OrbitPathPoint(BaseModel):
    x: float
    y: float
    z: float


class StreamFrame(BaseModel):
    """WebSocket streaming frame — real-time satellite positions."""
    t: float
    positions: dict    # satellite_id → {"x": float, "y": float, "z": float}
    active_collisions: List[str]   # list of collision pair keys currently active
