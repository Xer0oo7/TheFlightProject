#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdbool.h>

/* Globals (matching original Python variables) */
double origin_lat  = 40.6413;
double origin_long = -73.7781;
const double rEarth = 6371000.0;   /* mean Earth radius (m) */
const double KNOT_TO_MPS = 0.514444;
const double EPS = 1e-9;

/* Flight dictionary equivalent */
typedef struct {
    double lat;
    double lon;
    double alt_m;
    double speed_m_s;        /* in knots, as per original code */
    double heading_deg;
    double vertical_rate_m_s;
    double timestamp_s;
} Flight;

/* Projected state struct */
typedef struct {
    double x, y, z;
    double vx, vy, vz;
    double dt, t_ref;
    double orig_lat, orig_lon, orig_alt;
} State;

/* Conflict result struct */
typedef struct {
    double tcpa_sec;
    bool   in_horizon;
    double dist_at_tcpa_m;
    double alt_diff_at_tcpa_m;
    bool   conflict;
    double pos1_lat_tcpa, pos1_lon_tcpa, pos1_alt_tcpa;
    double pos2_lat_tcpa, pos2_lon_tcpa, pos2_alt_tcpa;
} ConflictResult;

/* "calculation" class equivalent */
typedef struct {
    Flight t1;
    Flight t2;
    double t_ref;
    State  state1;
    State  state2;
} Calculation;

/* Function prototypes */
void LatitudeToENU(double lat, double lon, double altitude, double enu[3]);
void speed_heading_to_velocity(double speed, double heading_deg, bool speed_is_knots, double vel[2]);
State project_to_tref(Calculation *calc, Flight flight, bool speed_is_knots);
void enu_to_latlon(double x, double y, double *lat_deg, double *lon_deg);
void calculation_init(Calculation *calc, Flight t1, Flight t2);
ConflictResult compute_conflict(Calculation *calc, double horiz_thresh_m, double vert_thresh_m, double horizon_s);

/* Implementation */

void LatitudeToENU(double lat, double lon, double altitude, double enu[3]) {
    /*
        Equirectangular approximation: degrees to ENU (meters).
        Returns array [x_east_m, y_north_m, z_up_m]
        Uses globals origin_lat/origin_long.
    */
    double lat_r  = lat  * M_PI / 180.0;
    double lon_r  = lon  * M_PI / 180.0;
    double lat0_r = origin_lat  * M_PI / 180.0;
    double lon0_r = origin_long * M_PI / 180.0;

    double dlat = lat_r - lat0_r;
    double dlon = lon_r - lon0_r;

    double x = rEarth * dlon * cos((lat_r + lat0_r) / 2.0);
    double y = rEarth * dlat;
    double z = altitude;

    enu[0] = x;
    enu[1] = y;
    enu[2] = z;
}

void speed_heading_to_velocity(double speed, double heading_deg, bool speed_is_knots, double vel[2]) {
    /*
        Convert speed+heading -> vx (east), vy (north) in m/s.
        speed: numeric (knots by default)
        If speed_is_knots is false, speed is assumed already in m/s.
    */
    double sp = speed;
    if (speed_is_knots) {
        sp = sp * KNOT_TO_MPS;
    }
    double th = heading_deg * M_PI / 180.0;
    double vx = sp * sin(th);
    double vy = sp * cos(th);

    vel[0] = vx;
    vel[1] = vy;
}

State project_to_tref(Calculation *calc, Flight flight, bool speed_is_knots) {
    /*
        Project the given flight to calc->t_ref.
        Returns struct with x,y,z (m), vx,vy,vz (m/s), dt, t_ref.
    */
    State s;
    double dt = calc->t_ref - flight.timestamp_s;

    /* ENU at reported time */
    double enu[3];
    LatitudeToENU(flight.lat, flight.lon, flight.alt_m, enu);
    double x0 = enu[0];
    double y0 = enu[1];
    double z0 = enu[2];

    /* velocity (convert knots -> m/s if needed) */
    double vel[2];
    speed_heading_to_velocity(flight.speed_m_s, flight.heading_deg, speed_is_knots, vel);
    double vx = vel[0];
    double vy = vel[1];
    double vz = flight.vertical_rate_m_s;  /* already m/s */

    /* project to t_ref */
    double x_ref = x0 + vx * dt;
    double y_ref = y0 + vy * dt;
    double z_ref = z0 + vz * dt;

    s.x = x_ref;
    s.y = y_ref;
    s.z = z_ref;

    s.vx = vx;
    s.vy = vy;
    s.vz = vz;

    s.dt    = dt;
    s.t_ref = calc->t_ref;

    s.orig_lat = flight.lat;
    s.orig_lon = flight.lon;
    s.orig_alt = flight.alt_m;

    return s;
}

void enu_to_latlon(double x, double y, double *lat_deg, double *lon_deg) {
    /*
        Inverse of the equirectangular ENU approximation.
        Returns (lat_deg, lon_deg).
    */
    double lat0_r = origin_lat * M_PI / 180.0;
    double lon0_r = origin_long * M_PI / 180.0;

    double lat_r = y / rEarth + lat0_r;
    double lon_r = x / (rEarth * cos((lat_r + lat0_r) / 2.0)) + lon0_r;

    *lat_deg = lat_r * 180.0 / M_PI;
    *lon_deg = lon_r * 180.0 / M_PI;
}

void calculation_init(Calculation *calc, Flight t1, Flight t2) {
    /*
        Equivalent to Python __init__(self, t1, t2).
        t1, t2 have fields:
        lat, lon, alt_m, speed_m_s (in knots), heading_deg, vertical_rate_m_s, timestamp_s.
    */
    calc->t1 = t1;
    calc->t2 = t2;

    double ts1 = t1.timestamp_s;
    double ts2 = t2.timestamp_s;

    if (ts1 <= 0.0 || ts2 <= 0.0) {
        fprintf(stderr, "Both flights must include a valid 'timestamp_s' field (epoch seconds).\n");
        exit(1);
    }

    calc->t_ref = (ts1 > ts2) ? ts1 : ts2;

    /* project both flights right away */
    calc->state1 = project_to_tref(calc, t1, true);
    calc->state2 = project_to_tref(calc, t2, true);
}

ConflictResult compute_conflict(Calculation *calc,
                                double horiz_thresh_m,
                                double vert_thresh_m,
                                double horizon_s) {
    /*
        Compute TCPA/CPA + conflict boolean from calc->state1 and calc->state2.
        Returns:
          tcpa_sec, in_horizon, dist_at_tcpa_m, alt_diff_at_tcpa_m,
          conflict, pos1_tcpa, pos2_tcpa
    */
    ConflictResult result;
    State s1 = calc->state1;
    State s2 = calc->state2;

    /* relative horizontal vectors (A -> B) */
    double rx  = s2.x  - s1.x;
    double ry  = s2.y  - s1.y;
    double rvx = s2.vx - s1.vx;
    double rvy = s2.vy - s1.vy;

    double v_rel_sq = rvx * rvx + rvy * rvy;
    double tcpa;

    if (v_rel_sq <= EPS) {
        tcpa = 0.0;
    } else {
        tcpa = - (rx * rvx + ry * rvy) / v_rel_sq;
    }

    bool in_horizon = (tcpa >= 0.0) && (tcpa <= horizon_s);

    /* positions at tcpa */
    double p1x = s1.x + s1.vx * tcpa;
    double p1y = s1.y + s1.vy * tcpa;
    double p1z = s1.z + s1.vz * tcpa;

    double p2x = s2.x + s2.vx * tcpa;
    double p2y = s2.y + s2.vy * tcpa;
    double p2z = s2.z + s2.vz * tcpa;

    double dx = p1x - p2x;
    double dy = p1y - p2y;
    double dist = hypot(dx, dy);
    double alt_diff = fabs(p1z - p2z);

    bool conflict = in_horizon &&
                    (dist <= horiz_thresh_m) &&
                    (alt_diff <= vert_thresh_m);

    double lat1_cpa, lon1_cpa;
    double lat2_cpa, lon2_cpa;
    enu_to_latlon(p1x, p1y, &lat1_cpa, &lon1_cpa);
    enu_to_latlon(p2x, p2y, &lat2_cpa, &lon2_cpa);

    result.tcpa_sec          = tcpa;
    result.in_horizon        = in_horizon;
    result.dist_at_tcpa_m    = dist;
    result.alt_diff_at_tcpa_m= alt_diff;
    result.conflict          = conflict;

    result.pos1_lat_tcpa = lat1_cpa;
    result.pos1_lon_tcpa = lon1_cpa;
    result.pos1_alt_tcpa = p1z;

    result.pos2_lat_tcpa = lat2_cpa;
    result.pos2_lon_tcpa = lon2_cpa;
    result.pos2_alt_tcpa = p2z;

    return result;
}

int main(void) {
    /*
        Example usage of the Calculation "class" with sample flight data.
        Equivalent to the Python __main__ block.
    */
    printf("======================================================================\n");
    printf("Flight Conflict Detection - Sample Demonstration\n");
    printf("======================================================================\n");

    /* Sample Flight 1: Aircraft heading East near JFK Airport */
    Flight flight1 = {
        .lat = 40.6413,
        .lon = -73.8781,
        .alt_m = 3000.0,
        .speed_m_s = 250.0,  /* knots */
        .heading_deg = 90.0, /* East */
        .vertical_rate_m_s = 0.0,
        .timestamp_s = 1000.0
    };

    /* Sample Flight 2: Aircraft heading West, converging with Flight 1 */
    Flight flight2 = {
        .lat = 40.6413,
        .lon = -73.6781,
        .alt_m = 3050.0,
        .speed_m_s = 250.0,  /* knots */
        .heading_deg = 270.0,/* West */
        .vertical_rate_m_s = 0.0,
        .timestamp_s = 1000.0
    };

    printf("\n--- Flight 1 Data ---\n");
    printf("Position: (%.4f°, %.4f°)\n", flight1.lat, flight1.lon);
    printf("Altitude: %.0f m\n", flight1.alt_m);
    printf("Speed: %.0f knots\n", flight1.speed_m_s);
    printf("Heading: %.0f° (East)\n", flight1.heading_deg);
    printf("Vertical Rate: %.1f m/s\n", flight1.vertical_rate_m_s);
    printf("Timestamp: %.0f s\n", flight1.timestamp_s);

    printf("\n--- Flight 2 Data ---\n");
    printf("Position: (%.4f°, %.4f°)\n", flight2.lat, flight2.lon);
    printf("Altitude: %.0f m\n", flight2.alt_m);
    printf("Speed: %.0f knots\n", flight2.speed_m_s);
    printf("Heading: %.0f° (West)\n", flight2.heading_deg);
    printf("Vertical Rate: %.1f m/s\n", flight2.vertical_rate_m_s);
    printf("Timestamp: %.0f s\n", flight2.timestamp_s);

    /* Create Calculation instance */
    printf("\n======================================================================\n");
    printf("Performing Conflict Analysis...\n");
    printf("======================================================================\n");

    Calculation calc;
    calculation_init(&calc, flight1, flight2);

    /* Display projected states */
    printf("\n--- Projected States at Reference Time ---\n");
    printf("Reference Time: %.0f s\n", calc.t_ref);
    printf("\nFlight 1 ENU Position: (%.1f, %.1f, %.1f) m\n",
           calc.state1.x, calc.state1.y, calc.state1.z);
    printf("Flight 1 Velocity: (%.2f, %.2f, %.2f) m/s\n",
           calc.state1.vx, calc.state1.vy, calc.state1.vz);

    printf("\nFlight 2 ENU Position: (%.1f, %.1f, %.1f) m\n",
           calc.state2.x, calc.state2.y, calc.state2.z);
    printf("Flight 2 Velocity: (%.2f, %.2f, %.2f) m/s\n",
           calc.state2.vx, calc.state2.vy, calc.state2.vz);

    /* Compute conflict with standard thresholds */
    ConflictResult result = compute_conflict(
        &calc,
        9260.0,  /* 5 nautical miles */
        305.0,   /* 1000 feet */
        600.0    /* 10 minutes */
    );

    printf("\n======================================================================\n");
    printf("Conflict Detection Results\n");
    printf("======================================================================\n");

    printf("\nTime to Closest Point of Approach (TCPA): %.1f seconds\n", result.tcpa_sec);
    printf("TCPA within horizon (0-600s): %s\n", result.in_horizon ? "True" : "False");

    printf("\nHorizontal distance at TCPA: %.1f m (%.2f NM)\n",
           result.dist_at_tcpa_m,
           result.dist_at_tcpa_m / 1852.0);
    printf("Vertical separation at TCPA: %.1f m (%.0f ft)\n",
           result.alt_diff_at_tcpa_m,
           result.alt_diff_at_tcpa_m / 0.3048);

    if (result.conflict) {
        printf("\n*** CONFLICT DETECTED! ***\n");
        printf("\nThresholds exceeded:\n");
        if (result.dist_at_tcpa_m <= 9260.0) {
            printf("  - Horizontal separation: %.1f m < 9260 m (5 NM)\n", result.dist_at_tcpa_m);
        }
        if (result.alt_diff_at_tcpa_m <= 305.0) {
            printf("  - Vertical separation: %.1f m < 305 m (1000 ft)\n", result.alt_diff_at_tcpa_m);
        }
    } else {
        printf("\n[OK] No Conflict\n");
    }

    printf("\n--- Positions at TCPA ---\n");
    printf("Flight 1: (%.4f°, %.4f°, %.0f m)\n",
           result.pos1_lat_tcpa, result.pos1_lon_tcpa, result.pos1_alt_tcpa);
    printf("Flight 2: (%.4f°, %.4f°, %.0f m)\n",
           result.pos2_lat_tcpa, result.pos2_lon_tcpa, result.pos2_alt_tcpa);

    /* Additional example: Non-conflicting scenario */
    printf("\n======================================================================\n");
    printf("Testing Non-Conflicting Scenario\n");
    printf("======================================================================\n");

    Flight flight3 = {
        .lat = 40.6413,
        .lon = -73.8781,
        .alt_m = 3000.0,
        .speed_m_s = 250.0,
        .heading_deg = 90.0,
        .vertical_rate_m_s = 0.0,
        .timestamp_s = 1000.0
    };

    Flight flight4 = {
        .lat = 40.6413,
        .lon = -73.6781,
        .alt_m = 6000.0, /* Much higher altitude */
        .speed_m_s = 250.0,
        .heading_deg = 270.0,
        .vertical_rate_m_s = 0.0,
        .timestamp_s = 1000.0
    };

    Calculation calc2;
    calculation_init(&calc2, flight3, flight4);
    ConflictResult result2 = compute_conflict(&calc2, 9260.0, 305.0, 600.0);

    printf("\nFlight 3 altitude: %.0f m\n", flight3.alt_m);
    printf("Flight 4 altitude: %.0f m\n", flight4.alt_m);
    printf("Vertical separation at TCPA: %.1f m (%.0f ft)\n",
           result2.alt_diff_at_tcpa_m,
           result2.alt_diff_at_tcpa_m / 0.3048);

    if (result2.conflict) {
        printf("\n*** CONFLICT DETECTED! ***\n");
    } else {
        printf("\n[OK] No Conflict - Sufficient vertical separation\n");
    }

    printf("\n======================================================================\n");
    printf("Demonstration Complete\n");
    printf("======================================================================\n");

    return 0;
}
