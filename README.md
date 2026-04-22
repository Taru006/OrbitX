# OrbitX — Satellite Collision Avoidance System

> Real-time LEO satellite collision detection and avoidance scheduling powered by algorithmic precision.

---

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Architecture

```
OrbitX/
├── backend/
│   ├── app/
│   │   ├── algorithms/
│   │   │   ├── orbit.py          # Keplerian orbital mechanics
│   │   │   ├── sweep.py          # Sweep line collision detection
│   │   │   ├── interval_tree.py  # Custom augmented BST interval tree
│   │   │   └── scheduler.py      # Greedy interval scheduling
│   │   ├── services/
│   │   │   └── simulation.py     # Simulation orchestration
│   │   ├── routers/
│   │   │   └── api.py            # REST + WebSocket endpoints
│   │   ├── models.py             # Pydantic data models
│   │   └── main.py               # FastAPI entry point
│   └── tests/
│       ├── test_sweep.py
│       ├── test_interval_tree.py
│       └── test_scheduler.py
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── OrbitalView/      # Three.js 3D visualization
│       │   ├── ControlPanel/     # Simulation controls
│       │   ├── ResultsPanel/     # Collision + schedule display
│       │   └── Timeline/         # SVG collision timeline
│       ├── hooks/
│       │   └── useSimulation.js  # Simulation state management
│       └── api/client.js         # REST + WebSocket client
└── .github/workflows/
    └── daily_simulation.yml      # Automated daily detection
```

---

## Algorithm Documentation

### 1. Sweep Line — Collision Detection

**Problem:** Detect which satellite pairs come within a danger threshold during a time window.

**Naive approach:** O(n² × T) — check every pair at every timestep.

**Sweep line approach:** O(T × n log n)

```
For each timestep t in [t_start, t_end]:
  1. Compute 3D position for each satellite — O(n)
  2. Sort satellites by X coordinate — O(n log n)
  3. Sliding window: for sat[i], compare with sat[j] while |X_i - X_j| < threshold
     → Only candidates that could possibly be within threshold in 3D — O(n + k)
  4. Compute full 3D distance for candidates — O(1) per pair
  5. Track state: when pair enters/exits danger zone → record interval
```

**Key insight:** Sorting by X creates a separating axis. Any pair with |X_i - X_j| ≥ threshold
*cannot* be within threshold km in 3D space, so we skip them entirely.

---

### 2. Interval Tree — Collision Interval Management

**Data structure:** Augmented BST where each node stores:
- `interval [low, high]` — collision time window
- `max_high` — maximum `high` in the subtree (augmentation key)

**Operations:**

| Operation | Time Complexity |
|---|---|
| Insert | O(log n) avg, O(n) worst (unbalanced) |
| Query overlapping | O(log n + k) |
| Delete | O(log n) |
| All intervals | O(n) |

**Overlap query pruning:**
```
query_overlapping([qL, qH]):
  If node.max_high < qL → skip entire subtree (no overlap possible)
  If node.interval.low > qH → skip right subtree (BST property)
```

**Implementation:** Fully iterative (uses explicit stacks) to avoid Python recursion limits.

---

### 3. Greedy Interval Scheduling — Manoeuvre Assignment

**Problem:** Given overlapping collision intervals, select the maximum non-overlapping set of manoeuvre slots.

**Algorithm (Activity Selection):**
```python
Sort events by end_time (ascending)  # O(n log n)
last_end = -∞
for event in sorted_events:
    if event.start_time >= last_end:   # No conflict
        schedule(event)
        last_end = event.end_time
    else:
        mark_unresolved(event)
```

**Proof of optimality:** Exchange argument — the greedy choice of "earliest finish"
is never worse than any other choice, provable by induction.

**Fuel cost heuristic:**
```
fuel_cost = duration × Δv_per_second × priority_factor
priority_factor = 1.0 + 0.5 / priority
```

**Time complexity:** O(n log n) sorting + O(n) scan = **O(n log n)** total

---

### 4. Orbital Mechanics

Satellite positions computed using **Keplerian orbital elements**:

| Parameter | Description |
|---|---|
| `semi_major_axis (a)` | Orbit size (km) |
| `eccentricity (e)` | Orbit shape (0=circle) |
| `inclination (i)` | Orbital tilt (degrees) |
| `raan (Ω)` | Right Ascension of Ascending Node |
| `arg_perigee (ω)` | Argument of perigee |
| `mean_anomaly_0 (M0)` | Initial phase |

**Position at time t:**
```
1. Mean motion:  n = √(μ/a³)
2. Mean anomaly: M = M0 + n·t
3. Eccentric anomaly E from Kepler's equation (Newton-Raphson)
4. True anomaly ν from E
5. Radius r = a(1 - e·cos E)
6. Rotate perifocal → ECI frame via Ω, i, ω
```

---

## API Reference

### REST Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/simulate` | Full simulation pipeline |
| `GET` | `/api/v1/collisions` | Last detected collisions |
| `GET` | `/api/v1/schedule` | Last manoeuvre plan |
| `GET` | `/api/v1/demo?n=20` | Quick demo with random satellites |
| `WS` | `/api/v1/stream` | Real-time position streaming |

### Collision Event
```json
{
  "satellite_a": "SAT-0001",
  "satellite_b": "SAT-0011",
  "start_time": 39720.0,
  "end_time": 39720.0,
  "min_distance": 65.8,
  "min_distance_time": 39720.0,
  "priority": 3
}
```

### Manoeuvre Slot
```json
{
  "manoeuvre_id": "MNV-A1B2C3D4",
  "satellite_id": "SAT-0001",
  "start_time": 39720.0,
  "end_time": 39720.0,
  "priority": 3,
  "fuel_cost": 0.030,
  "collision_event_id": "SAT-0001_SAT-0011_39720",
  "status": "SCHEDULED"
}
```

---

## Performance

| Scenario | n | Time |
|---|---|---|
| 20 satellites, 24h | 20 | ~0.1s |
| 100 satellites, 24h | 100 | ~1–3s |
| 1000 satellites, 1h | 1000 | ~5–15s |

Algorithm guarantees O(n log n) — scales to 1000+ satellites.

---

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Coverage:
- `test_sweep.py` — 7 tests (empty cases, known collisions, performance)
- `test_interval_tree.py` — 12 tests (insert, query, delete, scale)
- `test_scheduler.py` — 10 tests (greedy optimality, fuel cost, priorities)
