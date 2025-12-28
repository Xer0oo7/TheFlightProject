import re
import math
import numpy as np

# Copy the calculation class from test_engine.py
# keep your globals (you used origin_long in the original)
origin_lat = 40.6413
origin_long = -73.7781
rEarth = 6371000.0    # mean Earth radius (m) - use 6371000 for simple ENU
KNOT_TO_MPS = 0.514444
EPS = 1e-9

class calculation:
    def __init__(self, t1: dict, t2: dict):
        """
        t1, t2 must be dicts with keys:
        lat, lon, alt_m, speed_m_s (in knots), heading_deg, vertical_rate_m_s, timestamp_s
        """
        self.flightData = {"t1": t1, "t2": t2}

        # compute t_ref = max(timestamp1, timestamp2) and store
        ts1 = float(t1.get("timestamp_s", 0.0))
        ts2 = float(t2.get("timestamp_s", 0.0))
        if ts1 <= 0.0 or ts2 <= 0.0:
            raise ValueError("Both flights must include a valid 'timestamp_s' field (epoch seconds).")
        self.t_ref = max(ts1, ts2)

        # project both flights right away
        self.state1 = self.project_to_tref(t1)
        self.state2 = self.project_to_tref(t2)

    def LatitudeToENU(self, lat, lon, altitude):
        """
        Equirectangular approximation: degrees to ENU (meters).
        Returns numpy array [x_east_m, y_north_m, z_up_m]
        Note: uses globals origin_lat/origin_long defined above.
        """
        lat_r = math.radians(lat)
        lon_r = math.radians(lon)
        lat0_r = math.radians(origin_lat)
        lon0_r = math.radians(origin_long)

        dlat = lat_r - lat0_r
        dlon = lon_r - lon0_r

        x = rEarth * dlon * math.cos((lat_r + lat0_r) / 2.0)
        y = rEarth * dlat
        z = altitude
        return np.array([x, y, z], dtype=float)

    def speed_heading_to_velocity(self, speed, heading_deg, speed_is_knots=True):
        """
        Convert speed+heading -> vx (east), vy (north) in m/s.
        speed: numeric (knots by default)
        If speed_is_knots is False, speed is assumed already in m/s.
        """
        sp = float(speed)
        if speed_is_knots:
            sp = sp * KNOT_TO_MPS
        th = math.radians(float(heading_deg))
        vx = sp * math.sin(th)
        vy = sp * math.cos(th)
        return np.array([vx, vy], dtype=float)

    def project_to_tref(self, flight: dict, speed_is_knots: bool = True) -> dict:
        """
        Project the given flight dict to self.t_ref.
        Returns dict with x,y,z (m), vx,vy,vz (m/s), dt, t_ref.
        """
        dt = float(self.t_ref) - float(flight["timestamp_s"])

        # ENU at reported time
        enu = self.LatitudeToENU(flight["lat"], flight["lon"], flight["alt_m"])
        x0, y0, z0 = float(enu[0]), float(enu[1]), float(enu[2])

        # velocity (convert knots -> m/s if needed)
        vel = self.speed_heading_to_velocity(flight["speed_m_s"], flight["heading_deg"], speed_is_knots)
        vx, vy = float(vel[0]), float(vel[1])
        vz = float(flight.get("vertical_rate_m_s", 0.0))  # assumed m/s already

        # project to t_ref
        x_ref = x0 + vx * dt
        y_ref = y0 + vy * dt
        z_ref = z0 + vz * dt

        return {
            "x": x_ref, "y": y_ref, "z": z_ref,
            "vx": vx, "vy": vy, "vz": vz,
            "dt": dt, "t_ref": float(self.t_ref),
            "orig_lat": flight["lat"], "orig_lon": flight["lon"], "orig_alt": flight["alt_m"]
        }

    def enu_to_latlon(self, x, y):
        """Inverse of the equirectangular ENU approximation. Returns (lat_deg, lon_deg)."""
        lat0_r = math.radians(origin_lat)
        lon0_r = math.radians(origin_long)
        lat_r = y / rEarth + lat0_r
        lon_r = x / (rEarth * math.cos((lat_r + lat0_r) / 2.0)) + lon0_r
        return math.degrees(lat_r), math.degrees(lon_r)

    def compute_conflict(self, horiz_thresh_m=9260.0, vert_thresh_m=305.0, horizon_s=600.0):
        """
        Compute TCPA/CPA + conflict boolean from self.state1 and self.state2.
        Returns minimal dict:
          {
            "tcpa_sec", "in_horizon", "dist_at_tcpa_m", "alt_diff_at_tcpa_m",
            "conflict", "pos1_tcpa", "pos2_tcpa"
          }
        """
        s1 = self.state1
        s2 = self.state2

        # relative horizontal vectors (A -> B)
        rx = s2["x"] - s1["x"]
        ry = s2["y"] - s1["y"]
        rvx = s2["vx"] - s1["vx"]
        rvy = s2["vy"] - s1["vy"]

        v_rel_sq = rvx * rvx + rvy * rvy
        if v_rel_sq <= EPS:
            tcpa = 0.0
        else:
            tcpa = - (rx * rvx + ry * rvy) / v_rel_sq

        in_horizon = (tcpa >= 0.0) and (tcpa <= float(horizon_s))

        # positions at tcpa
        p1x = s1["x"] + s1["vx"] * tcpa
        p1y = s1["y"] + s1["vy"] * tcpa
        p1z = s1["z"] + s1["vz"] * tcpa

        p2x = s2["x"] + s2["vx"] * tcpa
        p2y = s2["y"] + s2["vy"] * tcpa
        p2z = s2["z"] + s2["vz"] * tcpa

        dist = math.hypot(p1x - p2x, p1y - p2y)
        alt_diff = abs(p1z - p2z)

        conflict = in_horizon and (dist <= float(horiz_thresh_m)) and (alt_diff <= float(vert_thresh_m))

        lat1_cpa, lon1_cpa = self.enu_to_latlon(p1x, p1y)
        lat2_cpa, lon2_cpa = self.enu_to_latlon(p2x, p2y)

        return {
            "tcpa_sec": float(tcpa),
            "in_horizon": bool(in_horizon),
            "dist_at_tcpa_m": float(dist),
            "alt_diff_at_tcpa_m": float(alt_diff),
            "conflict": bool(conflict),
            "pos1_tcpa": (lat1_cpa, lon1_cpa, float(p1z)),
            "pos2_tcpa": (lat2_cpa, lon2_cpa, float(p2z))
        }

def parse_flight(line):
    parts = line.strip().split(',')
    if len(parts) != 7:
        return None
    try:
        return {
            "lat": float(parts[0]),
            "lon": float(parts[1]),
            "alt_m": float(parts[2]),
            "speed_m_s": float(parts[3]),  # knots
            "heading_deg": float(parts[4]),
            "vertical_rate_m_s": float(parts[5]),
            "timestamp_s": float(parts[6])
        }
    except ValueError:
        return None

def parse_testcases(filename):
    test_cases = []
    with open(filename, 'r') as f:
        lines = f.readlines()
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("TEST CASE"):
            # Extract case number
            match = re.match(r"TEST CASE (\d+): (.+)", line)
            if match:
                case_num = int(match.group(1))
                title = match.group(2)
                i += 1
                description = ""
                expected = ""
                flights = []
                while i < len(lines):
                    line = lines[i].strip()
                    if line.startswith("Description:"):
                        description = line[13:]
                    elif line.startswith("Expected:"):
                        expected = line[10:]
                    elif re.match(r"^-?\d+\.\d+,", line):
                        flight = parse_flight(line)
                        if flight:
                            flights.append(flight)
                    elif line.startswith("TEST CASE") or line == "":
                        break
                    i += 1
                if flights:
                    test_cases.append({
                        "case_num": case_num,
                        "title": title,
                        "description": description,
                        "expected": expected,
                        "flights": flights
                    })
            else:
                i += 1
        else:
            i += 1
    return test_cases

def check_conflicts(flights):
    conflicts = []
    for a in range(len(flights)):
        for b in range(a + 1, len(flights)):
            calc = calculation(flights[a], flights[b])
            result = calc.compute_conflict()
            if result['conflict']:
                conflicts.append((a, b, result))
    return conflicts

if __name__ == "__main__":
    test_cases = parse_testcases("testcases.txt")
    
    for tc in test_cases:
        print(f"\nTEST CASE {tc['case_num']}: {tc['title']}")
        print(f"Description: {tc['description']}")
        print(f"Expected: {tc['expected']}")
        print(f"Flights: {len(tc['flights'])}")
        
        conflicts = check_conflicts(tc['flights'])
        
        has_conflict = len(conflicts) > 0
        expected_conflict = "CONFLICT" in tc['expected']
        
        if has_conflict == expected_conflict:
            print("PASS")
        else:
            print("FAIL")
            if has_conflict:
                print(f"  Unexpected conflicts: {len(conflicts)}")
                for a, b, res in conflicts[:3]:  # show first 3
                    print(f"    Flights {a+1} and {b+1}: TCPA={res['tcpa_sec']:.1f}s, dist={res['dist_at_tcpa_m']:.1f}m, alt_diff={res['alt_diff_at_tcpa_m']:.1f}m")
            else:
                print("  No conflicts detected, but expected some")
        
        print("-" * 50)