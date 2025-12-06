import math
import numpy as np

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


if __name__ == "__main__":
    """
    Example usage of the calculation class with sample flight data.
    Run this file directly to see a demonstration of conflict detection.
    """
    print("=" * 70)
    print("Flight Conflict Detection - Sample Demonstration")
    print("=" * 70)
    
    # Sample Flight 1: Aircraft heading East near JFK Airport
    flight1 = {
        "lat": 40.6413,
        "lon": -73.8781,
        "alt_m": 3000.0,
        "speed_m_s": 250.0,  # knots
        "heading_deg": 90.0,  # East
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    # Sample Flight 2: Aircraft heading West, converging with Flight 1
    flight2 = {
        "lat": 40.6413,
        "lon": -73.6781,
        "alt_m": 3050.0,
        "speed_m_s": 250.0,  # knots
        "heading_deg": 270.0,  # West
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    print("\n--- Flight 1 Data ---")
    print(f"Position: ({flight1['lat']:.4f}°, {flight1['lon']:.4f}°)")
    print(f"Altitude: {flight1['alt_m']:.0f} m")
    print(f"Speed: {flight1['speed_m_s']:.0f} knots")
    print(f"Heading: {flight1['heading_deg']:.0f}° (East)")
    print(f"Vertical Rate: {flight1['vertical_rate_m_s']:.1f} m/s")
    print(f"Timestamp: {flight1['timestamp_s']:.0f} s")
    
    print("\n--- Flight 2 Data ---")
    print(f"Position: ({flight2['lat']:.4f}°, {flight2['lon']:.4f}°)")
    print(f"Altitude: {flight2['alt_m']:.0f} m")
    print(f"Speed: {flight2['speed_m_s']:.0f} knots")
    print(f"Heading: {flight2['heading_deg']:.0f}° (West)")
    print(f"Vertical Rate: {flight2['vertical_rate_m_s']:.1f} m/s")
    print(f"Timestamp: {flight2['timestamp_s']:.0f} s")
    
    # Create calculation instance
    print("\n" + "=" * 70)
    print("Performing Conflict Analysis...")
    print("=" * 70)
    
    calc = calculation(flight1, flight2)
    
    # Display projected states
    print("\n--- Projected States at Reference Time ---")
    print(f"Reference Time: {calc.t_ref:.0f} s")
    print(f"\nFlight 1 ENU Position: ({calc.state1['x']:.1f}, {calc.state1['y']:.1f}, {calc.state1['z']:.1f}) m")
    print(f"Flight 1 Velocity: ({calc.state1['vx']:.2f}, {calc.state1['vy']:.2f}, {calc.state1['vz']:.2f}) m/s")
    print(f"\nFlight 2 ENU Position: ({calc.state2['x']:.1f}, {calc.state2['y']:.1f}, {calc.state2['z']:.1f}) m")
    print(f"Flight 2 Velocity: ({calc.state2['vx']:.2f}, {calc.state2['vy']:.2f}, {calc.state2['vz']:.2f}) m/s")
    
    # Compute conflict with standard thresholds
    result = calc.compute_conflict(
        horiz_thresh_m=9260.0,  # 5 nautical miles
        vert_thresh_m=305.0,     # 1000 feet
        horizon_s=600.0          # 10 minutes
    )
    
    print("\n" + "=" * 70)
    print("Conflict Detection Results")
    print("=" * 70)
    print(f"\nTime to Closest Point of Approach (TCPA): {result['tcpa_sec']:.1f} seconds")
    print(f"TCPA within horizon (0-600s): {result['in_horizon']}")
    print(f"\nHorizontal distance at TCPA: {result['dist_at_tcpa_m']:.1f} m ({result['dist_at_tcpa_m']/1852:.2f} NM)")
    print(f"Vertical separation at TCPA: {result['alt_diff_at_tcpa_m']:.1f} m ({result['alt_diff_at_tcpa_m']/0.3048:.0f} ft)")
    
    print(f"\n{'*** CONFLICT DETECTED! ***' if result['conflict'] else '[OK] No Conflict'}")
    
    if result['conflict']:
        print("\nThresholds exceeded:")
        if result['dist_at_tcpa_m'] <= 9260.0:
            print(f"  - Horizontal separation: {result['dist_at_tcpa_m']:.1f} m < 9260 m (5 NM)")
        if result['alt_diff_at_tcpa_m'] <= 305.0:
            print(f"  - Vertical separation: {result['alt_diff_at_tcpa_m']:.1f} m < 305 m (1000 ft)")
    
    print("\n--- Positions at TCPA ---")
    lat1, lon1, alt1 = result['pos1_tcpa']
    lat2, lon2, alt2 = result['pos2_tcpa']
    print(f"Flight 1: ({lat1:.4f}°, {lon1:.4f}°, {alt1:.0f} m)")
    print(f"Flight 2: ({lat2:.4f}°, {lon2:.4f}°, {alt2:.0f} m)")
    
    # Additional example: Non-conflicting scenario
    print("\n" + "=" * 70)
    print("Testing Non-Conflicting Scenario")
    print("=" * 70)
    
    flight3 = {
        "lat": 40.6413,
        "lon": -73.8781,
        "alt_m": 3000.0,
        "speed_m_s": 250.0,
        "heading_deg": 90.0,
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    flight4 = {
        "lat": 40.6413,
        "lon": -73.6781,
        "alt_m": 6000.0,  # Much higher altitude
        "speed_m_s": 250.0,
        "heading_deg": 270.0,
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    calc2 = calculation(flight3, flight4)
    result2 = calc2.compute_conflict()
    
    print(f"\nFlight 3 altitude: {flight3['alt_m']:.0f} m")
    print(f"Flight 4 altitude: {flight4['alt_m']:.0f} m")
    print(f"Vertical separation at TCPA: {result2['alt_diff_at_tcpa_m']:.1f} m ({result2['alt_diff_at_tcpa_m']/0.3048:.0f} ft)")
    print(f"\n{'*** CONFLICT DETECTED! ***' if result2['conflict'] else '[OK] No Conflict - Sufficient vertical separation'}")
    
    print("\n" + "=" * 70)
    print("Demonstration Complete")
    print("=" * 70)
