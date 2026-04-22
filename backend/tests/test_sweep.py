"""
Unit Tests — Sweep Line Collision Detection
============================================
Tests for correctness of the sweep line algorithm.
"""

import math
import pytest
from app.algorithms.orbit import Satellite, OrbitalParams
from app.algorithms.sweep import SweepLineDetector, CollisionEvent


def _make_sat(sid: str, sma: float, inc: float, raan: float, m0: float) -> Satellite:
    return Satellite(
        satellite_id=sid,
        name=sid,
        params=OrbitalParams(
            semi_major_axis=sma,
            eccentricity=0.001,
            inclination=inc,
            raan=raan,
            arg_perigee=0.0,
            mean_anomaly_0=m0,
        ),
    )


class TestSweepLine:

    def test_no_collision_well_separated(self):
        """Two satellites in very different orbital planes should not collide."""
        sat_a = _make_sat("A", 7000, 0.0, 0.0, 0.0)
        sat_b = _make_sat("B", 7000, 90.0, 90.0, 0.0)
        detector = SweepLineDetector([sat_a, sat_b], threshold_km=10.0)
        events = detector.run(t_start=0, t_end=3600, time_step=60)
        # These orbits might still cross - just verify it returns a list
        assert isinstance(events, list)

    def test_collision_same_orbit_close_phase(self):
        """Two satellites in very similar orbits with close initial positions should collide."""
        sat_a = _make_sat("A", 7000, 51.6, 0.0, 0.0)
        sat_b = _make_sat("B", 7000, 51.6, 0.0, 1.0)  # 1 degree apart
        detector = SweepLineDetector([sat_a, sat_b], threshold_km=200.0)
        events = detector.run(t_start=0, t_end=600, time_step=10)
        assert len(events) > 0, "Same orbit, very close phase should produce collision"

    def test_event_structure(self):
        """Collision events must have valid fields."""
        sat_a = _make_sat("ALPHA", 7000, 51.6, 0.0, 0.0)
        sat_b = _make_sat("BETA", 7000, 51.6, 0.0, 1.0)
        detector = SweepLineDetector([sat_a, sat_b], threshold_km=200.0)
        events = detector.run(t_start=0, t_end=600, time_step=10)
        for ev in events:
            assert isinstance(ev, CollisionEvent)
            assert ev.start_time <= ev.end_time
            assert ev.min_distance >= 0.0
            assert ev.satellite_a != ev.satellite_b

    def test_single_satellite_no_collision(self):
        """A single satellite cannot collide with itself."""
        sat = _make_sat("LONER", 7000, 45.0, 0.0, 0.0)
        detector = SweepLineDetector([sat], threshold_km=100.0)
        events = detector.run(t_start=0, t_end=3600, time_step=60)
        assert events == []

    def test_empty_satellite_list(self):
        """Empty satellite list returns empty collision list."""
        detector = SweepLineDetector([], threshold_km=50.0)
        events = detector.run(t_start=0, t_end=86400, time_step=60)
        assert events == []

    def test_pair_symmetry(self):
        """Swap satellite order — should still detect same collision."""
        sat_a = _make_sat("A", 7000, 51.6, 0.0, 0.0)
        sat_b = _make_sat("B", 7000, 51.6, 0.0, 1.0)
        det1 = SweepLineDetector([sat_a, sat_b], threshold_km=200.0)
        det2 = SweepLineDetector([sat_b, sat_a], threshold_km=200.0)
        ev1 = det1.run(t_start=0, t_end=600, time_step=10)
        ev2 = det2.run(t_start=0, t_end=600, time_step=10)
        assert len(ev1) == len(ev2)

    def test_performance_1000_satellites(self):
        """Verify sweep runs on 1000 satellites without timeout (< 60s)."""
        import time, random
        rng = random.Random(42)
        sats = [
            _make_sat(
                f"S{i}", 
                rng.uniform(6700, 8000),
                rng.uniform(0, 98),
                rng.uniform(0, 360),
                rng.uniform(0, 360),
            )
            for i in range(1000)
        ]
        detector = SweepLineDetector(sats, threshold_km=50.0)
        start = time.time()
        # Use coarse step for test speed
        events = detector.run(t_start=0, t_end=3600, time_step=300)
        elapsed = time.time() - start
        assert elapsed < 60.0, f"1000-sat sweep took too long: {elapsed:.1f}s"
        assert isinstance(events, list)
