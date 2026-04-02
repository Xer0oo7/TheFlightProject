"""
Flight Conflict Detection Engine - Backend Module
Wraps the core calculation logic from test_engine.py into a reusable module.
"""

import math
import numpy as np
import random
import time

# ─── Constants ───────────────────────────────────────────────────────────────────
ORIGIN_LAT = 40.6413
ORIGIN_LON = -73.7781
R_EARTH = 6371000.0
KNOT_TO_MPS = 0.514444
EPS = 1e-9

# ─── Airline callsign prefixes ──────────────────────────────────────────────────
CALLSIGNS = [
    "AAL", "DAL", "UAL", "SWA", "JBU", "NKS", "ASA", "FFT",
    "SKW", "RPA", "ENY", "PDT", "BAW", "DLH", "AFR", "KLM",
    "EIN", "ACA", "JAL", "ANA", "QFA", "SIA", "UAE", "THY",
]


def generate_callsign():
    prefix = random.choice(CALLSIGNS)
    number = random.randint(100, 9999)
    return f"{prefix}{number}"


class ConflictEngine:
    """Core conflict detection engine using TCPA algorithm."""

    def __init__(self, origin_lat=ORIGIN_LAT, origin_lon=ORIGIN_LON):
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon

    def lat_lon_to_enu(self, lat, lon, altitude):
        lat_r = math.radians(lat)
        lon_r = math.radians(lon)
        lat0_r = math.radians(self.origin_lat)
        lon0_r = math.radians(self.origin_lon)
        dlat = lat_r - lat0_r
        dlon = lon_r - lon0_r
        x = R_EARTH * dlon * math.cos((lat_r + lat0_r) / 2.0)
        y = R_EARTH * dlat
        z = altitude
        return np.array([x, y, z], dtype=float)

    def enu_to_lat_lon(self, x, y):
        lat0_r = math.radians(self.origin_lat)
        lon0_r = math.radians(self.origin_lon)
        lat_r = y / R_EARTH + lat0_r
        lon_r = x / (R_EARTH * math.cos((lat_r + lat0_r) / 2.0)) + lon0_r
        return math.degrees(lat_r), math.degrees(lon_r)

    def speed_heading_to_velocity(self, speed_knots, heading_deg):
        sp = speed_knots * KNOT_TO_MPS
        th = math.radians(heading_deg)
        vx = sp * math.sin(th)
        vy = sp * math.cos(th)
        return vx, vy

    def compute_conflict(self, flight_a, flight_b,
                         horiz_thresh_m=9260.0,
                         vert_thresh_m=305.0,
                         horizon_s=600.0):
        """
        Compute TCPA and conflict status between two flights.
        Each flight is a dict with: lat, lon, alt_m, speed_knots, heading_deg,
        vertical_rate_mps, timestamp_s
        """
        ts1 = flight_a["timestamp_s"]
        ts2 = flight_b["timestamp_s"]
        t_ref = max(ts1, ts2)

        # Project flight A to t_ref
        dt_a = t_ref - ts1
        enu_a = self.lat_lon_to_enu(flight_a["lat"], flight_a["lon"], flight_a["alt_m"])
        vx_a, vy_a = self.speed_heading_to_velocity(flight_a["speed_knots"], flight_a["heading_deg"])
        vz_a = flight_a.get("vertical_rate_mps", 0.0)
        xa = enu_a[0] + vx_a * dt_a
        ya = enu_a[1] + vy_a * dt_a
        za = enu_a[2] + vz_a * dt_a

        # Project flight B to t_ref
        dt_b = t_ref - ts2
        enu_b = self.lat_lon_to_enu(flight_b["lat"], flight_b["lon"], flight_b["alt_m"])
        vx_b, vy_b = self.speed_heading_to_velocity(flight_b["speed_knots"], flight_b["heading_deg"])
        vz_b = flight_b.get("vertical_rate_mps", 0.0)
        xb = enu_b[0] + vx_b * dt_b
        yb = enu_b[1] + vy_b * dt_b
        zb = enu_b[2] + vz_b * dt_b

        # Relative position and velocity
        rx = xb - xa
        ry = yb - ya
        rvx = vx_b - vx_a
        rvy = vy_b - vy_a

        v_rel_sq = rvx * rvx + rvy * rvy
        if v_rel_sq <= EPS:
            tcpa = 0.0
        else:
            tcpa = -(rx * rvx + ry * rvy) / v_rel_sq

        in_horizon = 0.0 <= tcpa <= horizon_s

        # Positions at TCPA
        p1x = xa + vx_a * tcpa
        p1y = ya + vy_a * tcpa
        p1z = za + vz_a * tcpa
        p2x = xb + vx_b * tcpa
        p2y = yb + vy_b * tcpa
        p2z = zb + vz_b * tcpa

        dist = math.hypot(p1x - p2x, p1y - p2y)
        alt_diff = abs(p1z - p2z)
        conflict = in_horizon and dist <= horiz_thresh_m and alt_diff <= vert_thresh_m

        lat1, lon1 = self.enu_to_lat_lon(p1x, p1y)
        lat2, lon2 = self.enu_to_lat_lon(p2x, p2y)

        # Severity: critical (<60s), warning (<180s), caution (<600s)
        if conflict:
            if tcpa < 60:
                severity = "critical"
            elif tcpa < 180:
                severity = "warning"
            else:
                severity = "caution"
        else:
            severity = "none"

        return {
            "tcpa_sec": round(tcpa, 2),
            "in_horizon": in_horizon,
            "horiz_dist_m": round(dist, 1),
            "vert_dist_m": round(alt_diff, 1),
            "conflict": conflict,
            "severity": severity,
            "pos_a_at_tcpa": {"lat": round(lat1, 6), "lon": round(lon1, 6), "alt_m": round(p1z, 1)},
            "pos_b_at_tcpa": {"lat": round(lat2, 6), "lon": round(lon2, 6), "alt_m": round(p2z, 1)},
        }


class SimulationManager:
    """Manages simulated flight data and runs the detection engine."""

    def __init__(self):
        self.engine = ConflictEngine()
        self.flights = {}
        self.conflicts = []
        self.time_offset = 0.0
        self.base_time = time.time()
        self.speed_multiplier = 1.0
        self.paused = False
        self._init_scenario()

    def _init_scenario(self):
        """Load initial scenario from test case data."""
        scenarios = [
            # Test Case 1: Head-on
            {"lat": 40.6413, "lon": -73.7781, "alt_m": 3000.0, "speed_knots": 250.0,
             "heading_deg": 90.0, "vertical_rate_mps": 0.0},
            {"lat": 40.6413, "lon": -73.6781, "alt_m": 3000.0, "speed_knots": 250.0,
             "heading_deg": 270.0, "vertical_rate_mps": 0.0},
            # Test Case 2: Perpendicular
            {"lat": 40.6813, "lon": -73.7781, "alt_m": 5000.0, "speed_knots": 230.0,
             "heading_deg": 0.0, "vertical_rate_mps": 0.0},
            {"lat": 40.5913, "lon": -73.8381, "alt_m": 5000.0, "speed_knots": 230.0,
             "heading_deg": 45.0, "vertical_rate_mps": 0.0},
            # Test Case 10: Multi-aircraft congested area
            {"lat": 40.6413, "lon": -73.7781, "alt_m": 5000.0, "speed_knots": 250.0,
             "heading_deg": 45.0, "vertical_rate_mps": 0.0},
            {"lat": 40.6513, "lon": -73.7681, "alt_m": 5050.0, "speed_knots": 240.0,
             "heading_deg": 225.0, "vertical_rate_mps": 0.0},
            {"lat": 40.6313, "lon": -73.7681, "alt_m": 5020.0, "speed_knots": 260.0,
             "heading_deg": 135.0, "vertical_rate_mps": 2.0},
            {"lat": 40.6413, "lon": -73.7581, "alt_m": 4980.0, "speed_knots": 245.0,
             "heading_deg": 315.0, "vertical_rate_mps": -1.5},
            {"lat": 40.6513, "lon": -73.7881, "alt_m": 5010.0, "speed_knots": 255.0,
             "heading_deg": 90.0, "vertical_rate_mps": 0.5},
            # Additional high-altitude flights
            {"lat": 40.7013, "lon": -73.7281, "alt_m": 10000.0, "speed_knots": 300.0,
             "heading_deg": 200.0, "vertical_rate_mps": -3.0},
            {"lat": 40.5813, "lon": -73.8281, "alt_m": 8000.0, "speed_knots": 280.0,
             "heading_deg": 30.0, "vertical_rate_mps": 0.0},
            # Overtaking pair
            {"lat": 40.6613, "lon": -73.8081, "alt_m": 6000.0, "speed_knots": 220.0,
             "heading_deg": 45.0, "vertical_rate_mps": 0.0},
            {"lat": 40.6413, "lon": -73.8281, "alt_m": 6000.0, "speed_knots": 310.0,
             "heading_deg": 45.0, "vertical_rate_mps": 0.0},
        ]

        base_ts = 1000.0
        for i, s in enumerate(scenarios):
            callsign = generate_callsign()
            self.flights[callsign] = {
                "callsign": callsign,
                "lat": s["lat"],
                "lon": s["lon"],
                "alt_m": s["alt_m"],
                "speed_knots": s["speed_knots"],
                "heading_deg": s["heading_deg"],
                "vertical_rate_mps": s["vertical_rate_mps"],
                "timestamp_s": base_ts,
                "squawk": f"{random.randint(1000, 7777):04d}",
                "aircraft_type": random.choice(["B738", "A320", "B77W", "A321", "E175", "CRJ9", "B763", "A319"]),
            }

    def get_current_time(self):
        if self.paused:
            return self.base_time + self.time_offset
        return self.base_time + (time.time() - self.base_time) * self.speed_multiplier + self.time_offset

    def get_state(self):
        """Return current flight positions and conflicts."""
        current_time = self.get_current_time()

        # Update positions based on elapsed time
        projected_flights = {}
        for cs, f in self.flights.items():
            elapsed = (current_time - self.base_time)
            vx, vy = self.engine.speed_heading_to_velocity(f["speed_knots"], f["heading_deg"])
            vz = f["vertical_rate_mps"]

            enu = self.engine.lat_lon_to_enu(f["lat"], f["lon"], f["alt_m"])
            new_x = enu[0] + vx * elapsed
            new_y = enu[1] + vy * elapsed
            new_z = enu[2] + vz * elapsed

            new_lat, new_lon = self.engine.enu_to_lat_lon(new_x, new_y)

            projected_flights[cs] = {
                **f,
                "current_lat": round(new_lat, 6),
                "current_lon": round(new_lon, 6),
                "current_alt_m": round(new_z, 1),
                "enu_x": round(new_x, 1),
                "enu_y": round(new_y, 1),
                "timestamp_s": current_time,
            }

        # Detect conflicts between all pairs
        callsigns = list(projected_flights.keys())
        conflicts = []
        for i in range(len(callsigns)):
            for j in range(i + 1, len(callsigns)):
                fa = {
                    "lat": projected_flights[callsigns[i]]["current_lat"],
                    "lon": projected_flights[callsigns[i]]["current_lon"],
                    "alt_m": projected_flights[callsigns[i]]["current_alt_m"],
                    "speed_knots": projected_flights[callsigns[i]]["speed_knots"],
                    "heading_deg": projected_flights[callsigns[i]]["heading_deg"],
                    "vertical_rate_mps": projected_flights[callsigns[i]]["vertical_rate_mps"],
                    "timestamp_s": current_time,
                }
                fb = {
                    "lat": projected_flights[callsigns[j]]["current_lat"],
                    "lon": projected_flights[callsigns[j]]["current_lon"],
                    "alt_m": projected_flights[callsigns[j]]["current_alt_m"],
                    "speed_knots": projected_flights[callsigns[j]]["speed_knots"],
                    "heading_deg": projected_flights[callsigns[j]]["heading_deg"],
                    "vertical_rate_mps": projected_flights[callsigns[j]]["vertical_rate_mps"],
                    "timestamp_s": current_time,
                }
                result = self.engine.compute_conflict(fa, fb)
                if result["conflict"]:
                    conflicts.append({
                        "flight_a": callsigns[i],
                        "flight_b": callsigns[j],
                        **result
                    })

        # Sort by TCPA (most urgent first)
        conflicts.sort(key=lambda c: c["tcpa_sec"])

        return {
            "timestamp": round(current_time, 2),
            "flights": projected_flights,
            "conflicts": conflicts,
            "flight_count": len(projected_flights),
            "conflict_count": len(conflicts),
            "paused": self.paused,
            "speed": self.speed_multiplier,
        }

    def set_speed(self, multiplier):
        if not self.paused:
            self.time_offset += (time.time() - self.base_time) * (self.speed_multiplier - 1)
        self.speed_multiplier = max(0.1, min(10.0, multiplier))

    def toggle_pause(self):
        if self.paused:
            # Resuming
            self.base_time = time.time()
            self.paused = False
        else:
            # Pausing
            self.time_offset = self.get_current_time() - self.base_time
            self.paused = True
        return self.paused

    def reset(self):
        self.flights = {}
        self.conflicts = []
        self.time_offset = 0.0
        self.base_time = time.time()
        self.speed_multiplier = 1.0
        self.paused = False
        self._init_scenario()
