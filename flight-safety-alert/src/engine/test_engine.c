#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdbool.h>
#include <time.h>
#include <stdatomic.h>
#include <sched.h>
#include <sys/time.h>
#include <pthread.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* Globals (matching original Python variables) */
double origin_lat = 40.6413;
double origin_long = -73.7781;
const double rEarth = 6371000.0; /* mean Earth radius (m) */
const double KNOT_TO_MPS = 0.514444;
const double EPS = 1e-9;

/* Flight dictionary equivalent */
typedef struct
{
    double lat;
    double lon;
    double alt_m;
    double speed_m_s; /* in knots, as per original code */
    double heading_deg;
    double vertical_rate_m_s;
    double timestamp_s;
} Flight;

/* Projected state struct */
typedef struct
{
    double x, y, z;
    double vx, vy, vz;
    double dt, t_ref;
    double orig_lat, orig_lon, orig_alt;
} State;

/* Conflict result struct */
typedef struct
{
    double tcpa_sec;
    bool in_horizon;
    double dist_at_tcpa_m;
    double alt_diff_at_tcpa_m;
    bool conflict;
    double pos1_lat_tcpa, pos1_lon_tcpa, pos1_alt_tcpa;
    double pos2_lat_tcpa, pos2_lon_tcpa, pos2_alt_tcpa;
} ConflictResult;

/* Pair of flights to check */
typedef struct
{
    Flight a;
    Flight b;
} Pair;

/* Lightweight pair of indices to avoid copying Flight structs between threads */
typedef struct
{
    int ia;
    int ib;
} PairIdx;
/* Lock-free circular queue (ring buffer) for PairIdx using C11 atomics */
#define QSIZE 1024
_Static_assert((QSIZE & (QSIZE - 1)) == 0, "QSIZE must be power of two");
static PairIdx queue_pairs[QSIZE];
static atomic_size_t pair_head = 0; /* next to consume */
static atomic_size_t pair_tail = 0; /* next to produce */
static atomic_bool pair_ready[QSIZE];

#define RQSIZE 1024
_Static_assert((RQSIZE & (RQSIZE - 1)) == 0, "RQSIZE must be power of two");
/* Results queue stores indices + ConflictResult to avoid large copies */
static ConflictResult results_queue[RQSIZE];
static PairIdx results_pairs[RQSIZE];
static atomic_size_t result_head = 0; /* next to consume by output */
static atomic_size_t result_tail = 0; /* next to produce by consumers */
static atomic_bool result_ready[RQSIZE];

/* Control flags */
static atomic_bool producer_done = ATOMIC_VAR_INIT(false);
static atomic_bool work_done = ATOMIC_VAR_INIT(false); /* set when producer+consumers finished */

/* Counter for pairs processed */
static atomic_int pairs_processed = ATOMIC_VAR_INIT(0);

/* Global flights pointer for consumers/output to access without copying */
static Flight *g_flights = NULL;
static int g_n_flights = 0;

/* Helper: push pair into queue (blocks if full) */
/* push pair by indices (lock-free) -- single producer expected
   waits (spins + yields) if buffer is full */
void push_pair_indices(int ia, int ib)
{
    size_t mask = QSIZE - 1;
    size_t pos;
    while (1)
    {
        size_t tail = atomic_load_explicit(&pair_tail, memory_order_relaxed);
        size_t head = atomic_load_explicit(&pair_head, memory_order_acquire);
        if ((tail - head) >= QSIZE)
        {
            /* buffer full, yield briefly */
            struct timespec ts = {0, 1000000}; /* 1ms */
            nanosleep(&ts, NULL);
            continue;
        }
        /* reserve slot (single producer, relaxed is ok) */
        pos = tail;
        atomic_store_explicit(&pair_tail, tail + 1, memory_order_release);
        break;
    }
    size_t idx = pos & mask;
    queue_pairs[idx].ia = ia;
    queue_pairs[idx].ib = ib;
    atomic_store_explicit(&pair_ready[idx], true, memory_order_release);
}

/* Helper: pop pair from queue, returns 0 on success, -1 if producer_done and empty */
int pop_pair_indices(int *ia, int *ib)
{
    size_t mask = QSIZE - 1;
    while (1)
    {
        size_t head = atomic_load_explicit(&pair_head, memory_order_relaxed);
        size_t tail = atomic_load_explicit(&pair_tail, memory_order_acquire);
        if (head >= tail)
        {
            if (atomic_load_explicit(&producer_done, memory_order_acquire))
                return -1;
            /* empty: wait briefly */
            struct timespec ts = {0, 1000000};
            nanosleep(&ts, NULL);
            continue;
        }
        size_t pos = atomic_fetch_add_explicit(&pair_head, 1, memory_order_acq_rel);
        size_t idx = pos & mask;
        /* wait until producer marks this slot ready */
        while (!atomic_load_explicit(&pair_ready[idx], memory_order_acquire))
        {
            struct timespec ts = {0, 500000}; /* 0.5ms */
            nanosleep(&ts, NULL);
        }
        /* read and clear ready flag */
        *ia = queue_pairs[idx].ia;
        *ib = queue_pairs[idx].ib;
        atomic_store_explicit(&pair_ready[idx], false, memory_order_release);
        return 0;
    }
}

/* Push result */
/* push result (lock-free, multiple producers allowed) */
void push_result_indices(int ia, int ib, ConflictResult r)
{
    size_t mask = RQSIZE - 1;
    size_t pos = atomic_fetch_add_explicit(&result_tail, 1, memory_order_acq_rel);
    /* wait if buffer full */
    while ((pos - atomic_load_explicit(&result_head, memory_order_acquire)) >= RQSIZE)
    {
        struct timespec ts = {0, 1000000};
        nanosleep(&ts, NULL);
    }
    size_t idx = pos & mask;
    results_pairs[idx].ia = ia;
    results_pairs[idx].ib = ib;
    results_queue[idx] = r;
    atomic_store_explicit(&result_ready[idx], true, memory_order_release);
}

/* Pop result; returns 0 on success, -1 if producer_done and queue empty */
int pop_result_indices(int *ia, int *ib, ConflictResult *rout)
{
    size_t mask = RQSIZE - 1;
    while (1)
    {
        size_t head = atomic_load_explicit(&result_head, memory_order_relaxed);
        size_t tail = atomic_load_explicit(&result_tail, memory_order_acquire);
        if (head >= tail)
        {
            /* empty */
            if (atomic_load_explicit(&work_done, memory_order_acquire))
                return -1;
            struct timespec ts = {0, 1000000};
            nanosleep(&ts, NULL);
            continue;
        }
        size_t pos = atomic_fetch_add_explicit(&result_head, 1, memory_order_acq_rel);
        size_t idx = pos & mask;
        while (!atomic_load_explicit(&result_ready[idx], memory_order_acquire))
        {
            struct timespec ts = {0, 500000};
            nanosleep(&ts, NULL);
        }
        *ia = results_pairs[idx].ia;
        *ib = results_pairs[idx].ib;
        *rout = results_queue[idx];
        atomic_store_explicit(&result_ready[idx], false, memory_order_release);
        return 0;
    }
}

/* "calculation" class equivalent */
typedef struct
{
    Flight t1;
    Flight t2;
    double t_ref;
    State state1;
    State state2;
} Calculation;

/* Function prototypes */
void LatitudeToENU(double lat, double lon, double altitude, double enu[3]);
void speed_heading_to_velocity(double speed, double heading_deg, bool speed_is_knots, double vel[2]);
State project_to_tref(Calculation *calc, Flight flight, bool speed_is_knots);
void enu_to_latlon(double x, double y, double *lat_deg, double *lon_deg);
void calculation_init(Calculation *calc, Flight t1, Flight t2);
ConflictResult compute_conflict(Calculation *calc, double horiz_thresh_m, double vert_thresh_m, double horizon_s);

/* Implementation */

void LatitudeToENU(double lat, double lon, double altitude, double enu[3])
{
    /*
        Equirectangular approximation: degrees to ENU (meters).
        Returns array [x_east_m, y_north_m, z_up_m]
        Uses globals origin_lat/origin_long.
    */
    double lat_r = lat * M_PI / 180.0;
    double lon_r = lon * M_PI / 180.0;
    double lat0_r = origin_lat * M_PI / 180.0;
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

void speed_heading_to_velocity(double speed, double heading_deg, bool speed_is_knots, double vel[2])
{
    /*
        Convert speed+heading -> vx (east), vy (north) in m/s.
        speed: numeric (knots by default)
        If speed_is_knots is false, speed is assumed already in m/s.
    */
    double sp = speed;
    if (speed_is_knots)
    {
        sp = sp * KNOT_TO_MPS;
    }
    double th = heading_deg * M_PI / 180.0;
    double vx = sp * sin(th);
    double vy = sp * cos(th);

    vel[0] = vx;
    vel[1] = vy;
}

State project_to_tref(Calculation *calc, Flight flight, bool speed_is_knots)
{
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
    double vz = flight.vertical_rate_m_s; /* already m/s */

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

    s.dt = dt;
    s.t_ref = calc->t_ref;

    s.orig_lat = flight.lat;
    s.orig_lon = flight.lon;
    s.orig_alt = flight.alt_m;

    return s;
}

void enu_to_latlon(double x, double y, double *lat_deg, double *lon_deg)
{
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

void calculation_init(Calculation *calc, Flight t1, Flight t2)
{
    /*
        Equivalent to Python __init__(self, t1, t2).
        t1, t2 have fields:
        lat, lon, alt_m, speed_m_s (in knots), heading_deg, vertical_rate_m_s, timestamp_s.
    */
    calc->t1 = t1;
    calc->t2 = t2;

    double ts1 = t1.timestamp_s;
    double ts2 = t2.timestamp_s;

    if (ts1 <= 0.0 || ts2 <= 0.0)
    {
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
                                double horizon_s)
{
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
    double rx = s2.x - s1.x;
    double ry = s2.y - s1.y;
    double rvx = s2.vx - s1.vx;
    double rvy = s2.vy - s1.vy;

    double v_rel_sq = rvx * rvx + rvy * rvy;
    double tcpa;

    if (v_rel_sq <= EPS)
    {
        tcpa = 0.0;
    }
    else
    {
        tcpa = -(rx * rvx + ry * rvy) / v_rel_sq;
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

    result.tcpa_sec = tcpa;
    result.in_horizon = in_horizon;
    result.dist_at_tcpa_m = dist;
    result.alt_diff_at_tcpa_m = alt_diff;
    result.conflict = conflict;

    result.pos1_lat_tcpa = lat1_cpa;
    result.pos1_lon_tcpa = lon1_cpa;
    result.pos1_alt_tcpa = p1z;

    result.pos2_lat_tcpa = lat2_cpa;
    result.pos2_lon_tcpa = lon2_cpa;
    result.pos2_alt_tcpa = p2z;

    return result;
}

/* ---------------- Thread worker implementations ---------------- */

typedef struct
{
    Flight *flights;
    int n;
    double proximity_thresh_m; /* producer threshold to enqueue candidate pairs */
} ProducerArgs;

/* Producer: scans all pairs once and enqueues pairs within proximity */
void *producer_thread(void *arg)
{
    ProducerArgs *pargs = (ProducerArgs *)arg;
    Flight *flights = pargs->flights;
    int n = pargs->n;
    double proximity = pargs->proximity_thresh_m;

    /* Use a reference time equal to the max timestamp among flights */
    double t_ref = 0.0;
    for (int i = 0; i < n; ++i)
        if (flights[i].timestamp_s > t_ref)
            t_ref = flights[i].timestamp_s;

    /* Precompute states at t_ref for all flights */
    State *states = malloc(sizeof(State) * n);
    for (int i = 0; i < n; ++i)
    {
        Calculation tmp;
        tmp.t_ref = t_ref;
        states[i] = project_to_tref(&tmp, flights[i], true);
    }

    /* Enqueue candidate pairs whose horizontal distance <= proximity */
    for (int i = 0; i < n; ++i)
    {
        for (int j = i + 1; j < n; ++j)
        {
            double dx = states[i].x - states[j].x;
            double dy = states[i].y - states[j].y;
            double d = hypot(dx, dy);
            if (d <= proximity)
            {
                /* push indices only to avoid copying Flight structs */
                push_pair_indices(i, j);
            }
        }
    }

    free(states);

    /* signal completion to consumers */
    atomic_store_explicit(&producer_done, true, memory_order_release);

    /* consumers will stop when queue empty and producer_done true */

    return NULL;
}

/* Consumer: pop candidate pair, compute conflict, push result if conflict */
void *consumer_thread(void *arg)
{
    (void)arg;
    int ia, ib;
    while (pop_pair_indices(&ia, &ib) == 0)
    {
        atomic_fetch_add(&pairs_processed, 1);
        /* Access flights by index to avoid copying */
        Flight a = g_flights[ia];
        Flight b = g_flights[ib];
        Calculation calc;
        calculation_init(&calc, a, b);
        ConflictResult r = compute_conflict(&calc, 9260.0, 305.0, 600.0);
        if (r.conflict)
        {
            push_result_indices(ia, ib, r);
        }
    }
    return NULL;
}

/* Output thread: print results until producer_done and results empty */
void *output_thread(void *arg)
{
    (void)arg;
    int ia, ib;
    ConflictResult r;
    while (1)
    {
        int ok = pop_result_indices(&ia, &ib, &r);
        if (ok != 0)
            break;
        /* Print the conflict details (positions are already in result) */
        printf("[ALERT] Conflict detected: TCPA=%.1f s, horiz=%.1f m, vert=%.1f m\n",
               r.tcpa_sec, r.dist_at_tcpa_m, r.alt_diff_at_tcpa_m);
        printf("  Flight A pos at TCPA: (%.6f, %.6f, %.1f m)\n", r.pos1_lat_tcpa, r.pos1_lon_tcpa, r.pos1_alt_tcpa);
        printf("  Flight B pos at TCPA: (%.6f, %.6f, %.1f m)\n", r.pos2_lat_tcpa, r.pos2_lon_tcpa, r.pos2_alt_tcpa);
    }
    return NULL;
}

Flight best_case[10] = {
    {.lat = 40.1413, .lon = -73.7781, .alt_m = 1000.0, .speed_m_s = 230.0, .heading_deg = 45.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6413, .lon = -74.3781, .alt_m = 2200.0, .speed_m_s = 260.0, .heading_deg = 135.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 41.1413, .lon = -73.2781, .alt_m = 3400.0, .speed_m_s = 240.0, .heading_deg = 315.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6413, .lon = -72.6781, .alt_m = 4600.0, .speed_m_s = 210.0, .heading_deg = 270.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 41.6413, .lon = -73.7781, .alt_m = 5800.0, .speed_m_s = 280.0, .heading_deg = 180.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.1413, .lon = -74.8781, .alt_m = 7000.0, .speed_m_s = 200.0, .heading_deg = 60.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 42.1413, .lon = -72.2781, .alt_m = 8200.0, .speed_m_s = 250.0, .heading_deg = 300.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 39.6413, .lon = -73.2781, .alt_m = 9400.0, .speed_m_s = 270.0, .heading_deg = 120.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6413, .lon = -75.2781, .alt_m = 10600.0, .speed_m_s = 240.0, .heading_deg = 330.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 43.1413, .lon = -73.7781, .alt_m = 11800.0, .speed_m_s = 260.0, .heading_deg = 210.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0}};

Flight worst_case[10] = {
    {.lat = 40.6520, .lon = -73.7680, .alt_m = 3000.0, .speed_m_s = 250.0, .heading_deg = 225.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6306, .lon = -73.7886, .alt_m = 3050.0, .speed_m_s = 255.0, .heading_deg = 45.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6565, .lon = -73.7855, .alt_m = 2950.0, .speed_m_s = 245.0, .heading_deg = 135.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6280, .lon = -73.7670, .alt_m = 3020.0, .speed_m_s = 260.0, .heading_deg = 315.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6430, .lon = -73.7600, .alt_m = 2980.0, .speed_m_s = 240.0, .heading_deg = 200.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6490, .lon = -73.7890, .alt_m = 3010.0, .speed_m_s = 250.0, .heading_deg = 95.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6360, .lon = -73.7715, .alt_m = 2990.0, .speed_m_s = 235.0, .heading_deg = 350.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6475, .lon = -73.7725, .alt_m = 3030.0, .speed_m_s = 265.0, .heading_deg = 250.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6390, .lon = -73.7820, .alt_m = 3045.0, .speed_m_s = 245.0, .heading_deg = 80.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0},
    {.lat = 40.6450, .lon = -73.7770, .alt_m = 3005.0, .speed_m_s = 255.0, .heading_deg = 10.0, .vertical_rate_m_s = 0.0, .timestamp_s = 1000.0}};

int main(void)
{
    /*
        Example usage of the Calculation "class" with sample flight data.
        Equivalent to the Python __main__ block.
    */

    /* Use test data from TestData.txt */
    int n_flights = 10;
    Flight *flights = worst_case; /* or best_case for no conflicts */

    for (int iter = 0; iter < 10; iter++)
    {
        struct timeval start_total, end_total;
        gettimeofday(&start_total, NULL);

        /* expose flights to consumers/output as indices to avoid copies */
        g_flights = flights;
        g_n_flights = n_flights;

        /* spawn threads */
        pthread_t prod_th;
        pthread_t consumer_ths[2];
        pthread_t out_th;

        ProducerArgs pargs;
        pargs.flights = flights;
        pargs.n = n_flights;
        pargs.proximity_thresh_m = 1e9; /* large proximity check */

        /* start producer */
        if (pthread_create(&prod_th, NULL, producer_thread, &pargs) != 0)
        {
            fprintf(stderr, "Failed to create producer thread\n");
            return 1;
        }

        /* start consumers */
        for (int i = 0; i < 2; ++i)
        {
            if (pthread_create(&consumer_ths[i], NULL, consumer_thread, NULL) != 0)
            {
                fprintf(stderr, "Failed to create consumer thread %d\n", i);
                return 1;
            }
        }

        /* start output thread */
        if (pthread_create(&out_th, NULL, output_thread, NULL) != 0)
        {
            fprintf(stderr, "Failed to create output thread\n");
            return 1;
        }

        /* wait for producer */
        pthread_join(prod_th, NULL);

        /* wait for consumers to finish (they exit when producer_done and queue empty) */
        for (int i = 0; i < 2; ++i)
            pthread_join(consumer_ths[i], NULL);

        /* At this point, consumers have finished producing results; notify output thread to finish when queue drained */
        atomic_store_explicit(&work_done, true, memory_order_release);
        pthread_join(out_th, NULL);

        gettimeofday(&end_total, NULL);
        double elapsed = (end_total.tv_sec - start_total.tv_sec) + (end_total.tv_usec - start_total.tv_usec) / 1000000.0;
        printf("Iteration %d: %.6f seconds\n", iter + 1, elapsed);
    }

    /* Done */
    return 0;
}
