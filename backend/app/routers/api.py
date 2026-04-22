"""
API Router
==========
FastAPI REST endpoints + WebSocket for real-time streaming.
"""

from __future__ import annotations
import asyncio
import json
import time as time_module
from typing import List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, HTTPException
from fastapi.responses import JSONResponse

from app.models import SimulationRequest, SimulationResponse
from app.services.simulation import get_simulation_service, generate_random_satellites
from app.algorithms.orbit import get_position_3d, generate_orbit_path

router = APIRouter()

# ─── REST Endpoints ───────────────────────────────────────────────────────────

@router.post("/simulate", response_model=SimulationResponse)
async def run_simulation(request: SimulationRequest):
    """
    POST /simulate

    Accepts a list of satellites + simulation parameters.
    Runs:
      1. Sweep line collision detection
      2. Interval tree storage
      3. Greedy manoeuvre scheduling

    Returns collision events, manoeuvre schedule, and orbit paths.
    """
    service = get_simulation_service()
    try:
        result = service.run_simulation(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/collisions")
async def get_collisions():
    """
    GET /collisions

    Return the most recently detected collision events from the last simulation run.
    """
    service = get_simulation_service()
    collisions = service._last_collisions
    return {
        "count": len(collisions),
        "collisions": [
            {
                "satellite_a": ev.satellite_a,
                "satellite_b": ev.satellite_b,
                "start_time": ev.start_time,
                "end_time": ev.end_time,
                "min_distance": round(ev.min_distance, 3),
                "min_distance_time": ev.min_distance_time,
                "priority": ev.priority,
            }
            for ev in collisions
        ],
    }


@router.get("/schedule")
async def get_schedule():
    """
    GET /schedule

    Return the most recently computed avoidance manoeuvre plan.
    """
    service = get_simulation_service()
    schedule = service._last_schedule
    stats = service._last_stats or {}
    return {
        "manoeuvre_count": len(schedule),
        "statistics": stats,
        "manoeuvres": [
            {
                "manoeuvre_id": sl.manoeuvre_id,
                "satellite_id": sl.satellite_id,
                "start_time": sl.start_time,
                "end_time": sl.end_time,
                "priority": sl.priority,
                "fuel_cost": sl.fuel_cost,
                "collision_event_id": sl.collision_event_id,
                "status": sl.status,
            }
            for sl in schedule
        ],
    }


@router.get("/demo")
async def run_demo(
    n: int = Query(default=20, ge=2, le=1000, description="Number of random satellites"),
    seed: int = Query(default=42, description="Random seed for reproducibility"),
    threshold_km: float = Query(default=100.0, description="Collision threshold (km)"),
    hours: float = Query(default=24.0, description="Simulation window (hours)"),
):
    """
    GET /demo

    Quick demo endpoint: generates N random satellites and runs the full pipeline.
    Useful for testing without needing to POST satellite data.
    """
    from app.models import SatelliteModel, OrbitalParamsModel, SimulationRequest

    sats = generate_random_satellites(n, seed=seed)
    sat_models = [
        SatelliteModel(
            satellite_id=s.satellite_id,
            name=s.name,
            color=s.color,
            params=OrbitalParamsModel(
                semi_major_axis=s.params.semi_major_axis,
                eccentricity=s.params.eccentricity,
                inclination=s.params.inclination,
                raan=s.params.raan,
                arg_perigee=s.params.arg_perigee,
                mean_anomaly_0=s.params.mean_anomaly_0,
                priority=s.params.priority,
                fuel=s.params.fuel,
            ),
        )
        for s in sats
    ]

    request = SimulationRequest(
        satellites=sat_models,
        t_end=hours * 3600,
        time_step=60.0,
        threshold_km=threshold_km,
    )

    service = get_simulation_service()
    result = service.run_simulation(request)
    return result


# ─── WebSocket Streaming ──────────────────────────────────────────────────────

class ConnectionManager:
    """Manages active WebSocket connections for streaming."""

    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        self.active.remove(ws)

    async def broadcast(self, data: dict):
        disconnected = []
        for ws in self.active:
            try:
                await ws.send_json(data)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.active.remove(ws)


manager = ConnectionManager()


@router.websocket("/stream")
async def stream_positions(websocket: WebSocket):
    """
    WebSocket /stream

    Streams real-time satellite positions and active collision states.
    Client sends: { "speed": 1.0, "t_start": 0 }
    Server sends: StreamFrame every ~100ms

    Frame format:
      {
        "t": float,            // simulation time (seconds)
        "positions": {         // satellite positions
          "SAT-0001": {"x": float, "y": float, "z": float},
          ...
        },
        "active_collisions": ["SAT-0001_SAT-0002", ...]
      }
    """
    await manager.connect(websocket)
    service = get_simulation_service()

    sim_t = 0.0
    speed = 60.0        # Default: 1 minute per real second
    frame_interval = 0.1  # 10 Hz update rate

    try:
        # Non-blocking config receive (optional)
        try:
            config = await asyncio.wait_for(websocket.receive_json(), timeout=1.0)
            speed = float(config.get("speed", 60.0))
            sim_t = float(config.get("t_start", 0.0))
        except (asyncio.TimeoutError, Exception):
            pass

        while True:
            positions = service.get_current_positions(sim_t)
            active = service.get_active_collisions_at(sim_t)

            frame = {
                "t": round(sim_t, 1),
                "positions": positions,
                "active_collisions": active,
            }

            await websocket.send_json(frame)
            await asyncio.sleep(frame_interval)
            sim_t += speed * frame_interval

            # Check for client config update
            try:
                msg = await asyncio.wait_for(websocket.receive_json(), timeout=0.0)
                speed = float(msg.get("speed", speed))
                if "t_reset" in msg:
                    sim_t = float(msg["t_reset"])
            except (asyncio.TimeoutError, Exception):
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
