"""
Orbit Simulation Module
=======================
Models satellite positions as functions of time using Keplerian orbital mechanics.

Each satellite is described by:
  - semi_major_axis (a):  km — controls orbit size
  - eccentricity (e):     0 = circular, 0 < e < 1 = elliptical
  - inclination (i):      degrees — tilt relative to equatorial plane
  - raan (Ω):             Right Ascension of Ascending Node (degrees)
  - arg_perigee (ω):      Argument of Perigee (degrees)
  - mean_anomaly_0 (M0):  Initial mean anomaly at t=0 (degrees)
  - priority:             Integer priority level (1=highest)
  - fuel:                 Remaining fuel units

All positions returned in km (2D projection for sweep / 3D for visualization).

Time Complexity:
  - get_position(t): O(iterations) ≈ O(1) for given convergence tolerance
"""

import math
from dataclasses import dataclass, field
from typing import Tuple


# Earth's gravitational parameter μ = GM (km³/s²)
MU_EARTH: float = 398600.4418

# Earth's radius (km)
EARTH_RADIUS: float = 6371.0


@dataclass
class OrbitalParams:
    semi_major_axis: float       # km  (e.g. LEO ~6600–8000 km)
    eccentricity: float          # 0 ≤ e < 1
    inclination: float           # degrees
    raan: float                  # degrees (Right Ascension Ascending Node)
    arg_perigee: float           # degrees
    mean_anomaly_0: float        # degrees at t=0
    priority: int = 1            # 1 = highest priority
    fuel: float = 100.0          # fuel units (0–100)


@dataclass
class Satellite:
    satellite_id: str
    name: str
    params: OrbitalParams
    color: str = "#00e5ff"       # hex color for visualization


def _solve_kepler(M: float, e: float, tol: float = 1e-10, max_iter: int = 100) -> float:
    """
    Solve Kepler's equation M = E - e*sin(E) for eccentric anomaly E.
    Uses Newton-Raphson iteration.

    Args:
        M:    Mean anomaly (radians)
        e:    Eccentricity
        tol:  Convergence tolerance
        max_iter: Maximum iterations

    Returns:
        E: Eccentric anomaly (radians)
    """
    E = M if e < 0.8 else math.pi  # Initial guess
    for _ in range(max_iter):
        dE = (M - E + e * math.sin(E)) / (1.0 - e * math.cos(E))
        E += dE
        if abs(dE) < tol:
            break
    return E


def get_position_3d(sat: Satellite, t: float) -> Tuple[float, float, float]:
    """
    Compute satellite's 3D Cartesian position at time t (seconds from epoch).

    Steps:
      1. Compute mean motion n = sqrt(μ / a³)
      2. Advance mean anomaly: M = M0 + n*t
      3. Solve Kepler's equation for eccentric anomaly E
      4. Compute true anomaly ν from E
      5. Compute radius r and position in orbital plane (perifocal frame)
      6. Rotate to ECI frame via inclination, RAAN, arg_perigee

    Time Complexity: O(1) amortized (fixed Newton-Raphson iterations)
    """
    p = sat.params
    a = p.semi_major_axis
    e = p.eccentricity
    i = math.radians(p.inclination)
    Omega = math.radians(p.raan)
    omega = math.radians(p.arg_perigee)
    M0 = math.radians(p.mean_anomaly_0)

    # Mean motion (rad/s)
    n = math.sqrt(MU_EARTH / (a ** 3))

    # Mean anomaly at time t
    M = (M0 + n * t) % (2 * math.pi)

    # Eccentric anomaly
    E = _solve_kepler(M, e)

    # True anomaly
    sin_nu = math.sqrt(1 - e * e) * math.sin(E) / (1 - e * math.cos(E))
    cos_nu = (math.cos(E) - e) / (1 - e * math.cos(E))
    nu = math.atan2(sin_nu, cos_nu)

    # Radius in orbital plane
    r = a * (1 - e * math.cos(E))

    # Position in perifocal (PQW) frame
    x_peri = r * math.cos(nu)
    y_peri = r * math.sin(nu)

    # Rotation matrices: PQW → ECI
    # R3(-Ω) * R1(-i) * R3(-ω)
    cos_O, sin_O = math.cos(Omega), math.sin(Omega)
    cos_i, sin_i = math.cos(i), math.sin(i)
    cos_w, sin_w = math.cos(omega), math.sin(omega)

    # Combined rotation
    Rx = (cos_O * cos_w - sin_O * sin_w * cos_i) * x_peri + \
         (-cos_O * sin_w - sin_O * cos_w * cos_i) * y_peri
    Ry = (sin_O * cos_w + cos_O * sin_w * cos_i) * x_peri + \
         (-sin_O * sin_w + cos_O * cos_w * cos_i) * y_peri
    Rz = (sin_w * sin_i) * x_peri + (cos_w * sin_i) * y_peri

    return (Rx, Ry, Rz)


def get_position_2d(sat: Satellite, t: float) -> Tuple[float, float]:
    """
    Compute satellite's 2D projected position (X, Y) at time t.
    Projects onto the X-Y equatorial plane (ignores Z).
    Used by the sweep line for proximity detection.
    """
    x, y, _ = get_position_3d(sat, t)
    return (x, y)


def distance_3d(sat_a: Satellite, sat_b: Satellite, t: float) -> float:
    """
    Compute Euclidean 3D distance between two satellites at time t (km).
    Time Complexity: O(1)
    """
    ax, ay, az = get_position_3d(sat_a, t)
    bx, by, bz = get_position_3d(sat_b, t)
    return math.sqrt((ax - bx) ** 2 + (ay - by) ** 2 + (az - bz) ** 2)


def orbital_period(sat: Satellite) -> float:
    """
    Compute the orbital period T = 2π * sqrt(a³/μ) in seconds.
    """
    a = sat.params.semi_major_axis
    return 2 * math.pi * math.sqrt(a ** 3 / MU_EARTH)


def generate_orbit_path(sat: Satellite, num_points: int = 180) -> list:
    """
    Generate a list of 3D points along one complete orbit for visualization.
    Returns list of (x, y, z) tuples over one orbital period.
    """
    T = orbital_period(sat)
    return [get_position_3d(sat, t) for t in [T * k / num_points for k in range(num_points + 1)]]
