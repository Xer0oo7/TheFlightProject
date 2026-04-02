"""
Flight Conflict Detection Engine - JFK TRACON Simulation
Realistic terminal radar approach control simulation centered on JFK International Airport.
Models arrivals, departures, overflights, and go-arounds with engineered conflict scenarios.
"""

import math
import numpy as np
import random
import time

# ─── Constants ───────────────────────────────────────────────────────────────────
# JFK Airport: 40.6413°N, 73.7781°W — Runways 22L/22R configuration
ORIGIN_LAT = 40.6413
ORIGIN_LON = -73.7781
R_EARTH = 6371000.0
KNOT_TO_MPS = 0.514444
FT_TO_M = 0.3048
EPS = 1e-9

# ─── Realistic airline data ─────────────────────────────────────────────────────
AIRLINES = {
    # US Carriers at JFK
    "AAL": {"name": "American Airlines", "types": ["B738", "A321", "B77W", "B789"]},
    "DAL": {"name": "Delta Air Lines", "types": ["A320", "A321", "B763", "A339"]},
    "JBU": {"name": "JetBlue Airways", "types": ["A320", "A321", "E190"]},
    "UAL": {"name": "United Airlines", "types": ["B738", "B752", "B77W"]},
    # International carriers to JFK
    "BAW": {"name": "British Airways", "types": ["B77W", "A388", "B789"]},
    "DLH": {"name": "Lufthansa", "types": ["A346", "B748", "A359"]},
    "AFR": {"name": "Air France", "types": ["A388", "B77W", "A359"]},
    "UAE": {"name": "Emirates", "types": ["A388", "B77W"]},
    "SIA": {"name": "Singapore Airlines", "types": ["A359", "B77W"]},
    "ACA": {"name": "Air Canada", "types": ["B738", "A321", "B77W"]},
    "JAL": {"name": "Japan Airlines", "types": ["B77W", "B789"]},
    "THY": {"name": "Turkish Airlines", "types": ["B77W", "A333"]},
    "QFA": {"name": "Qantas", "types": ["A388", "B789"]},
    "KLM": {"name": "KLM Royal Dutch", "types": ["B77W", "B789"]},
    "NKS": {"name": "Spirit Airlines", "types": ["A320", "A321"]},
    "SWA": {"name": "Southwest Airlines", "types": ["B738", "B38M"]},
    "FFT": {"name": "Frontier Airlines", "types": ["A320", "A321"]},
    "RPA": {"name": "Republic Airways", "types": ["E175", "E170"]},
    "SKW": {"name": "SkyWest Airlines", "types": ["CRJ9", "E175"]},
}

# Flight phase constants
PHASE_APPROACH = "APPROACH"
PHASE_DEPARTURE = "DEPARTURE"
PHASE_OVERFLIGHT = "OVERFLIGHT"
PHASE_GO_AROUND = "GO_AROUND"

# ─── Route data ──────────────────────────────────────────────────────────────────
ARRIVAL_ROUTES = {
    "CAMRN": {"from": "NE", "cities": ["Boston", "Hartford", "Providence"]},
    "ROBER": {"from": "SE", "cities": ["Miami", "Charlotte", "Atlanta"]},
    "LENDY": {"from": "SW", "cities": ["Philadelphia", "Washington", "Dallas"]},
    "MERIT": {"from": "NW", "cities": ["Chicago", "Detroit", "Toronto"]},
    "PARCH": {"from": "E",  "cities": ["London", "Paris", "Dublin"]},
}

DEPARTURE_ROUTES = {
    "GREKI": {"to": "NE", "cities": ["Boston", "Montreal"]},
    "BETTE": {"to": "SE", "cities": ["Miami", "San Juan"]},
    "DEEZZ": {"to": "SW", "cities": ["Dallas", "Houston", "LAX"]},
    "RNGRR": {"to": "NW", "cities": ["Chicago", "Minneapolis"]},
    "HAPIE": {"to": "E",  "cities": ["London", "Paris", "Frankfurt"]},
}

_used_callsigns = set()


def _json_safe(value):
    """Recursively convert NumPy values into JSON-serializable primitives."""
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    if isinstance(value, np.ndarray):
        return [_json_safe(item) for item in value.tolist()]
    if isinstance(value, np.generic):
        return value.item()
    return value


def generate_callsign(airline_code=None):
    global _used_callsigns
    if airline_code is None:
        airline_code = random.choice(list(AIRLINES.keys()))
    for _ in range(100):
        number = random.randint(100, 9999)
        cs = f"{airline_code}{number}"
        if cs not in _used_callsigns:
            _used_callsigns.add(cs)
            return cs, airline_code
    cs = f"{airline_code}{random.randint(10000, 99999)}"
    _used_callsigns.add(cs)
    return cs, airline_code


class ConflictEngine:
    """Core TCPA conflict detection engine."""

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
        ts1 = flight_a["timestamp_s"]
        ts2 = flight_b["timestamp_s"]
        t_ref = max(ts1, ts2)

        dt_a = t_ref - ts1
        enu_a = self.lat_lon_to_enu(flight_a["lat"], flight_a["lon"], flight_a["alt_m"])
        vx_a, vy_a = self.speed_heading_to_velocity(flight_a["speed_knots"], flight_a["heading_deg"])
        vz_a = flight_a.get("vertical_rate_mps", 0.0)
        xa = enu_a[0] + vx_a * dt_a
        ya = enu_a[1] + vy_a * dt_a
        za = enu_a[2] + vz_a * dt_a

        dt_b = t_ref - ts2
        enu_b = self.lat_lon_to_enu(flight_b["lat"], flight_b["lon"], flight_b["alt_m"])
        vx_b, vy_b = self.speed_heading_to_velocity(flight_b["speed_knots"], flight_b["heading_deg"])
        vz_b = flight_b.get("vertical_rate_mps", 0.0)
        xb = enu_b[0] + vx_b * dt_b
        yb = enu_b[1] + vy_b * dt_b
        zb = enu_b[2] + vz_b * dt_b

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
    """Manages realistic JFK TRACON simulation with arrivals, departures,
    overflights, and engineered conflict scenarios."""

    def __init__(self):
        self.engine = ConflictEngine()
        self.flights = {}
        self.conflicts = []
        self.time_offset = 0.0
        self.base_time = time.time()
        self.speed_multiplier = 1.0
        self.paused = False
        self._init_scenario()

    # ─── Helpers for placing flights ──────────────────────────────────────────

    def _place_at_bearing_range(self, bearing_deg, range_nm, alt_ft):
        """Place a flight at a given bearing and range from JFK."""
        range_m = range_nm * 1852
        bearing_rad = math.radians(bearing_deg)
        x = range_m * math.sin(bearing_rad)
        y = range_m * math.cos(bearing_rad)
        lat, lon = self.engine.enu_to_lat_lon(x, y)
        return lat, lon, alt_ft * FT_TO_M

    def _heading_toward_jfk(self, lat, lon):
        """Calculate heading from a point toward JFK."""
        dlat = ORIGIN_LAT - lat
        dlon = ORIGIN_LON - lon
        heading = math.degrees(math.atan2(dlon, dlat))
        if heading < 0:
            heading += 360
        return round(heading, 1)

    def _heading_away_jfk(self, lat, lon):
        """Calculate heading from JFK away from a point (opposite)."""
        h = self._heading_toward_jfk(lat, lon)
        return (h + 180) % 360

    def _add_flight(self, airline_code, lat, lon, alt_m, speed_knots,
                    heading_deg, vertical_rate_mps, phase, route_fix,
                    origin=None, destination=None, squawk=None):
        callsign, acode = generate_callsign(airline_code)
        aircraft_type = random.choice(AIRLINES[acode]["types"])

        if squawk is None:
            if phase == PHASE_APPROACH:
                squawk = f"{random.randint(1200, 1277):04d}"
            elif phase == PHASE_DEPARTURE:
                squawk = f"{random.randint(3001, 3777):04d}"
            elif phase == PHASE_GO_AROUND:
                squawk = f"{random.randint(4001, 4777):04d}"
            else:
                squawk = f"{random.randint(5001, 5777):04d}"

        self.flights[callsign] = {
            "callsign": callsign,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "alt_m": round(alt_m, 1),
            "speed_knots": speed_knots,
            "heading_deg": round(heading_deg, 1),
            "vertical_rate_mps": round(vertical_rate_mps, 2),
            "timestamp_s": 1000.0,
            "squawk": squawk,
            "aircraft_type": aircraft_type,
            "phase": phase,
            "route_fix": route_fix,
            "origin": origin or "",
            "destination": destination or "",
            "airline": AIRLINES[acode]["name"],
        }
        return callsign

    # ─── Scenario Builder ─────────────────────────────────────────────────────

    def _init_scenario(self):
        """Build realistic JFK TRACON traffic scenario."""
        global _used_callsigns
        _used_callsigns = set()
        self.flights = {}

        # ═══════════════════════════════════════════════════════════════════
        # ARRIVALS — Descending toward JFK from multiple approach fixes
        # JFK Runway 22L/22R config: final approach heading ~220°
        # ═══════════════════════════════════════════════════════════════════

        # ── CAMRN arrivals (from NE — Boston, Hartford) ──────────────────
        lat, lon, alt = self._place_at_bearing_range(45, 28, 12000)
        self._add_flight("DAL", lat, lon, alt, 250, 220.0, -5.0,
                         PHASE_APPROACH, "CAMRN",
                         origin="BOS", destination="JFK")

        lat, lon, alt = self._place_at_bearing_range(50, 22, 8000)
        self._add_flight("JBU", lat, lon, alt, 220, 225.0, -4.5,
                         PHASE_APPROACH, "CAMRN",
                         origin="BDL", destination="JFK")

        # ── ROBER arrivals (from SE — Miami, Charlotte, Atlanta) ─────────
        lat, lon, alt = self._place_at_bearing_range(160, 30, 14000)
        self._add_flight("AAL", lat, lon, alt, 260, 340.0, -5.5,
                         PHASE_APPROACH, "ROBER",
                         origin="MIA", destination="JFK")

        lat, lon, alt = self._place_at_bearing_range(170, 24, 10000)
        self._add_flight("DAL", lat, lon, alt, 240, 345.0, -4.0,
                         PHASE_APPROACH, "ROBER",
                         origin="CLT", destination="JFK")

        # ── LENDY arrivals (from SW — Philly, DC) ────────────────────────
        lat, lon, alt = self._place_at_bearing_range(230, 26, 11000)
        self._add_flight("UAL", lat, lon, alt, 245, 50.0, -4.5,
                         PHASE_APPROACH, "LENDY",
                         origin="IAD", destination="JFK")

        lat, lon, alt = self._place_at_bearing_range(240, 20, 7000)
        self._add_flight("AAL", lat, lon, alt, 210, 45.0, -3.5,
                         PHASE_APPROACH, "LENDY",
                         origin="PHL", destination="JFK")

        # ── MERIT arrivals (from NW — Chicago, Toronto) ──────────────────
        lat, lon, alt = self._place_at_bearing_range(315, 25, 10000)
        self._add_flight("ACA", lat, lon, alt, 250, 140.0, -5.0,
                         PHASE_APPROACH, "MERIT",
                         origin="YYZ", destination="JFK")

        lat, lon, alt = self._place_at_bearing_range(320, 32, 15000)
        self._add_flight("DAL", lat, lon, alt, 270, 135.0, -5.5,
                         PHASE_APPROACH, "MERIT",
                         origin="ORD", destination="JFK")

        # ── PARCH arrivals (from E — Transatlantic) ──────────────────────
        lat, lon, alt = self._place_at_bearing_range(85, 35, 18000)
        self._add_flight("BAW", lat, lon, alt, 280, 260.0, -6.0,
                         PHASE_APPROACH, "PARCH",
                         origin="LHR", destination="JFK")

        lat, lon, alt = self._place_at_bearing_range(90, 28, 12000)
        self._add_flight("DLH", lat, lon, alt, 260, 265.0, -5.0,
                         PHASE_APPROACH, "PARCH",
                         origin="FRA", destination="JFK")

        lat, lon, alt = self._place_at_bearing_range(80, 22, 8000)
        self._add_flight("AFR", lat, lon, alt, 230, 255.0, -3.5,
                         PHASE_APPROACH, "PARCH",
                         origin="CDG", destination="JFK")

        # ═══════════════════════════════════════════════════════════════════
        # DEPARTURES — Climbing out from JFK on SID routes
        # ═══════════════════════════════════════════════════════════════════

        # ── GREKI departure (NE toward Boston) ───────────────────────────
        lat, lon, alt = self._place_at_bearing_range(40, 8, 5000)
        self._add_flight("JBU", lat, lon, alt, 250, 40.0, 8.0,
                         PHASE_DEPARTURE, "GREKI",
                         origin="JFK", destination="BOS")

        # ── BETTE departure (SE toward Miami) ────────────────────────────
        lat, lon, alt = self._place_at_bearing_range(150, 10, 6000)
        self._add_flight("AAL", lat, lon, alt, 280, 155.0, 7.5,
                         PHASE_DEPARTURE, "BETTE",
                         origin="JFK", destination="MIA")

        # ── DEEZZ departure (SW toward LAX) ──────────────────────────────
        lat, lon, alt = self._place_at_bearing_range(250, 6, 3500)
        self._add_flight("DAL", lat, lon, alt, 220, 250.0, 10.0,
                         PHASE_DEPARTURE, "DEEZZ",
                         origin="JFK", destination="LAX")

        # ── RNGRR departure (NW toward Chicago) ─────────────────────────
        lat, lon, alt = self._place_at_bearing_range(310, 9, 5500)
        self._add_flight("UAL", lat, lon, alt, 260, 310.0, 8.5,
                         PHASE_DEPARTURE, "RNGRR",
                         origin="JFK", destination="ORD")

        # ── HAPIE departure (E toward London — heavy) ────────────────────
        lat, lon, alt = self._place_at_bearing_range(75, 12, 8000)
        self._add_flight("BAW", lat, lon, alt, 300, 75.0, 9.0,
                         PHASE_DEPARTURE, "HAPIE",
                         origin="JFK", destination="LHR")

        # ── Additional departure (SE toward SJU) ─────────────────────────
        lat, lon, alt = self._place_at_bearing_range(165, 5, 2500)
        self._add_flight("JBU", lat, lon, alt, 200, 165.0, 12.0,
                         PHASE_DEPARTURE, "BETTE",
                         origin="JFK", destination="SJU")

        # ═══════════════════════════════════════════════════════════════════
        # OVERFLIGHTS — High altitude transits across TRACON
        # ═══════════════════════════════════════════════════════════════════

        # EWR → overflight heading east
        lat, lon, alt = self._place_at_bearing_range(300, 18, 33000)
        self._add_flight("UAE", lat, lon, alt, 480, 120.0, 0.0,
                         PHASE_OVERFLIGHT, "TRANSIT",
                         origin="DXB", destination="EWR")

        # Transatlantic overflight heading west
        lat, lon, alt = self._place_at_bearing_range(60, 25, 35000)
        self._add_flight("SIA", lat, lon, alt, 490, 250.0, 0.0,
                         PHASE_OVERFLIGHT, "TRANSIT",
                         origin="SIN", destination="EWR")

        # North-south overflight
        lat, lon, alt = self._place_at_bearing_range(350, 20, 34000)
        self._add_flight("THY", lat, lon, alt, 470, 180.0, 0.0,
                         PHASE_OVERFLIGHT, "TRANSIT",
                         origin="IST", destination="GIG")

        # ═══════════════════════════════════════════════════════════════════
        # ENGINEERED CONFLICTS — These will trigger TCPA alerts
        # ═══════════════════════════════════════════════════════════════════

        # ── CONFLICT 1: Head-on — Arrival from NE meets departure climbing NE ──
        # DAL arrival from NE at FL070, heading 220° (toward JFK)
        lat, lon, alt = self._place_at_bearing_range(42, 14, 7000)
        cs_c1a = self._add_flight("DAL", lat, lon, alt, 230, 222.0, -4.0,
                         PHASE_APPROACH, "CAMRN",
                         origin="BTV", destination="JFK")

        # JBU departure climbing NE at FL060, heading 40° (away from JFK)
        lat, lon, alt = self._place_at_bearing_range(40, 5, 6000)
        cs_c1b = self._add_flight("JBU", lat, lon, alt, 250, 42.0, 6.0,
                         PHASE_DEPARTURE, "GREKI",
                         origin="JFK", destination="PVD")

        # ── CONFLICT 2: Converging approaches — Two arrivals on crossing paths ──
        # AAL approach from south, heading ~350° toward JFK
        lat, lon, alt = self._place_at_bearing_range(175, 16, 6000)
        cs_c2a = self._add_flight("AAL", lat, lon, alt, 210, 350.0, -3.0,
                         PHASE_APPROACH, "ROBER",
                         origin="ATL", destination="JFK")

        # NKS approach from west, heading ~090° crossing the first approach
        lat, lon, alt = self._place_at_bearing_range(260, 14, 6200)
        cs_c2b = self._add_flight("NKS", lat, lon, alt, 220, 80.0, -2.8,
                         PHASE_APPROACH, "LENDY",
                         origin="FLL", destination="JFK")

        # ── CONFLICT 3: Altitude bust — Arrival descending through departure ──
        # KLM heavy descending steeply through FL055
        lat, lon, alt = self._place_at_bearing_range(95, 15, 7500)
        cs_c3a = self._add_flight("KLM", lat, lon, alt, 240, 270.0, -7.0,
                         PHASE_APPROACH, "PARCH",
                         origin="AMS", destination="JFK")

        # FFT departure climbing through FL055 on crossing track
        lat, lon, alt = self._place_at_bearing_range(110, 10, 4500)
        cs_c3b = self._add_flight("FFT", lat, lon, alt, 230, 120.0, 6.5,
                         PHASE_DEPARTURE, "BETTE",
                         origin="JFK", destination="MCO")

        # ── CONFLICT 4: Go-around into arrival stream ──────────────────────
        # JAL go-around: missed approach, climbing back into the traffic flow
        lat, lon, alt = self._place_at_bearing_range(220, 3, 1500)
        cs_c4a = self._add_flight("JAL", lat, lon, alt, 180, 40.0, 10.0,
                         PHASE_GO_AROUND, "MISSED",
                         origin="NRT", destination="JFK",
                         squawk="7600")

        # RPA regional on approach behind, descending into the go-around
        lat, lon, alt = self._place_at_bearing_range(40, 10, 4000)
        cs_c4b = self._add_flight("RPA", lat, lon, alt, 190, 220.0, -3.5,
                         PHASE_APPROACH, "CAMRN",
                         origin="SYR", destination="JFK")

        # ── CONFLICT 5: Overtake on same approach path ────────────────────
        # SKW slow regional on approach
        lat, lon, alt = self._place_at_bearing_range(48, 18, 9000)
        cs_c5a = self._add_flight("SKW", lat, lon, alt, 180, 225.0, -3.0,
                         PHASE_APPROACH, "CAMRN",
                         origin="PWM", destination="JFK")

        # QFA fast heavy behind, closing rapidly on same approach
        lat, lon, alt = self._place_at_bearing_range(48, 24, 9200)
        cs_c5b = self._add_flight("QFA", lat, lon, alt, 280, 225.0, -3.5,
                         PHASE_APPROACH, "CAMRN",
                         origin="SYD", destination="JFK")

    # ─── State and Projection ─────────────────────────────────────────────────

    def get_current_time(self):
        if self.paused:
            return self.base_time + self.time_offset
        return self.base_time + (time.time() - self.base_time) * self.speed_multiplier + self.time_offset

    def get_state(self):
        current_time = self.get_current_time()

        projected_flights = {}
        for cs, f in self.flights.items():
            elapsed = (current_time - self.base_time)
            vx, vy = self.engine.speed_heading_to_velocity(f["speed_knots"], f["heading_deg"])
            vz = f["vertical_rate_mps"]

            enu = self.engine.lat_lon_to_enu(f["lat"], f["lon"], f["alt_m"])
            new_x = enu[0] + vx * elapsed
            new_y = enu[1] + vy * elapsed
            new_z = enu[2] + vz * elapsed

            # Altitude floor/ceiling: arrivals don't go below 200m, keep climbing flights reasonable
            if f["phase"] == PHASE_APPROACH and new_z < 200:
                new_z = 200
            elif f["phase"] == PHASE_GO_AROUND and new_z < 300:
                new_z = max(300, new_z)
            elif f["phase"] == PHASE_DEPARTURE and new_z > 15000:
                new_z = 15000
            elif f["phase"] == PHASE_OVERFLIGHT:
                new_z = f["alt_m"]  # stay level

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

        # Pairwise conflict detection
        callsigns = list(projected_flights.keys())
        conflicts = []
        for i in range(len(callsigns)):
            for j in range(i + 1, len(callsigns)):
                pf_i = projected_flights[callsigns[i]]
                pf_j = projected_flights[callsigns[j]]

                # Skip overflight-vs-overflight at high altitude (well separated)
                if (pf_i.get("phase") == PHASE_OVERFLIGHT and
                    pf_j.get("phase") == PHASE_OVERFLIGHT):
                    continue

                fa = {
                    "lat": pf_i["current_lat"],
                    "lon": pf_i["current_lon"],
                    "alt_m": pf_i["current_alt_m"],
                    "speed_knots": pf_i["speed_knots"],
                    "heading_deg": pf_i["heading_deg"],
                    "vertical_rate_mps": pf_i["vertical_rate_mps"],
                    "timestamp_s": current_time,
                }
                fb = {
                    "lat": pf_j["current_lat"],
                    "lon": pf_j["current_lon"],
                    "alt_m": pf_j["current_alt_m"],
                    "speed_knots": pf_j["speed_knots"],
                    "heading_deg": pf_j["heading_deg"],
                    "vertical_rate_mps": pf_j["vertical_rate_mps"],
                    "timestamp_s": current_time,
                }
                result = self.engine.compute_conflict(fa, fb)
                if result["conflict"]:
                    conflicts.append({
                        "flight_a": callsigns[i],
                        "flight_b": callsigns[j],
                        "phase_a": pf_i.get("phase", ""),
                        "phase_b": pf_j.get("phase", ""),
                        **result
                    })

        conflicts.sort(key=lambda c: c["tcpa_sec"])

        return _json_safe({
            "timestamp": round(current_time, 2),
            "flights": projected_flights,
            "conflicts": conflicts,
            "flight_count": len(projected_flights),
            "conflict_count": len(conflicts),
            "paused": self.paused,
            "speed": self.speed_multiplier,
        })

    def set_speed(self, multiplier):
        if not self.paused:
            self.time_offset += (time.time() - self.base_time) * (self.speed_multiplier - 1)
        self.speed_multiplier = max(0.1, min(10.0, multiplier))

    def toggle_pause(self):
        if self.paused:
            self.base_time = time.time()
            self.paused = False
        else:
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
