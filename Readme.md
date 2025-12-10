# ✈️ Flight Safety Alert: AI-Based Aircraft Proximity Conflict Prediction

An advanced real-time conflict detection and early warning system for Air Traffic Control (ATC) that predicts aircraft separation violations up to **30 minutes in advance**.

**Status:** Active Development | **License:** MIT

---

## 📋 Table of Contents

- [Overview](#overview)
- [Project Goals](#project-goals)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Conflict Detection Engine](#conflict-detection-engine)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Research Questions](#research-questions)
- [Future Work](#future-work)
- [Contributing](#contributing)

---

## 📝 Overview

Current ATC conflict detection systems typically provide alerts only **minutes before** separation loss, limiting controllers' ability to apply preventive strategies. This project develops an **ML-powered predictive system** that identifies potential conflicts **30+ minutes in advance**.

### Key Capabilities

| Capability                  | Details                                                    |
| --------------------------- | ---------------------------------------------------------- |
| **Data Source**             | Real-time ADS-B telemetry (FlightRadar24, OpenSky Network) |
| **Prediction Horizon**      | ≥30 minutes lookahead                                      |
| **Alert Metric**            | Probability + Time-to-Closest-Approach (TCPA)              |
| **Minimum Safe Separation** | 5 NM horizontal, 1,000 ft vertical (configurable)          |
| **Output**                  | Real-time alerts, dashboard visualizations, data logs      |

---

## 🎯 Project Goals

| Goal                                 | Priority     | Status         |
| ------------------------------------ | ------------ | -------------- |
| Build ML-driven early warning system | **Critical** | In Progress    |
| Achieve 30-minute lookahead          | **Critical** | In Progress    |
| Real-time processing (<100 ms/pair)  | **High**     | In Progress    |
| Scalable to 1000+ concurrent flights | **High**     | Design Phase   |
| Reduce false alarms                  | **High**     | Model Training |
| Interpretable predictions            | **Medium**   | Future Work    |

---

## 📦 Key Features

| Feature                      | Status | Description                                              |
| ---------------------------- | ------ | -------------------------------------------------------- |
| Real-time ADS-B ingestion    | ✅     | Stream flight data from multiple sources                 |
| Flight trajectory projection | ✅     | Compute future positions using vector kinematics         |
| Pairwise conflict scoring    | ✅     | Analyze all flight pairs for risk                        |
| Proximity filtering          | ✅     | Fast spatial index (H3, Ball Tree) to reduce comparisons |
| ML-based prediction          | 🔄     | Gradient Boosting, LSTM, and hybrid models               |
| Alert generation             | ✅     | Timestamped alerts with metrics                          |
| Dashboard visualization      | 🔄     | Web UI with Mapbox/Leaflet                               |
| Historical analytics         | ✅     | Conflict logging and evaluation                          |

---

## 🛫 System Architecture

### High-Level Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                  FlightRadar24 / OpenSky API               │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│              Data Ingest & Preprocessing                    │
│  (fetch, validate, cache aircraft metadata)                │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│            Feature Engineering & Trajectory Projection      │
│  • Speed/Heading → Velocity vectors (ENU)                  │
│  • Kalman filtering for state smoothing                    │
│  • Equirectangular projection (lat/lon → meters)           │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│         Spatial Indexing & Proximity Filtering              │
│  • H3 / Ball Tree for fast nearest-neighbor search         │
│  • Reduce O(n²) comparisons to O(n log n)                  │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│         Conflict Detection Engine (C + pthreads)            │
│  • Producer: Filter proximity candidates                   │
│  • Consumers: Compute TCPA/CPA per pair                    │
│  • Output: Conflict alerts to results queue                │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│        ML Risk Scoring & Alert Generation                   │
│  • Gradient Boosting for conflict probability              │
│  • Filter by confidence threshold                          │
│  • Log alerts with timestamps & metrics                    │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│              ATC Dashboard & Visualization                  │
│  (Flask API + Web UI with real-time updates)               │
└─────────────────────────────────────────────────────────────┘
```

---

## ⚙️ Technology Stack

| Component            | Technology                 | Purpose                                         |
| -------------------- | -------------------------- | ----------------------------------------------- |
| **Language**         | Python 3.9+, C11           | Data pipeline, high-performance engine          |
| **Data Processing**  | NumPy, Pandas              | Trajectory arrays, feature engineering          |
| **Geospatial**       | H3, GeoPy, SciPy           | Spatial indexing, distance calculations         |
| **ML Frameworks**    | XGBoost, LightGBM, PyTorch | Model training & inference                      |
| **Concurrency (C)**  | pthreads, C11 Atomics      | Lock-free ring buffers for real-time processing |
| **Web API**          | Flask / FastAPI            | Alert service & data endpoints                  |
| **Frontend**         | React, Mapbox/Leaflet      | ATC dashboard visualization                     |
| **Database**         | PostgreSQL (PostGIS)       | Trajectory history, alerts                      |
| **Testing**          | pytest                     | Unit & integration tests                        |
| **Containerization** | Docker                     | Deployment & reproducibility                    |

---

## 🔧 Conflict Detection Engine

### Overview

The **conflict detection engine** (`src/engine/test_engine.c`) is a high-performance C implementation using **lock-free concurrent queues** with C11 atomics. It processes all candidate flight pairs to compute time-to-closest-approach (TCPA) and detect separation violations in real-time.

**Key Achievement:** Sub-millisecond latency per pair with zero mutex contention.

### Architecture

#### Producer–Consumer Pipeline

```
┌──────────────────────────────────────────────────────────────┐
│ Producer Thread                                              │
│ ─ Precomputes states at reference time for all flights      │
│ ─ Scans all pairs for proximity (< 10 km)                   │
│ ─ Enqueues candidate pairs into lock-free ring buffer       │
└────────────────────┬─────────────────────────────────────────┘
                     │
                     ▼
        ┌────────────────────────────┐
        │  Lock-Free Pair Queue      │
        │  (QSIZE=1024, C11 atomics) │
        └────────────────────────────┘
                     │
        ┌────────────┴────────────┬────────────┐
        ▼                         ▼            ▼
┌──────────────────┐     ┌──────────────────┐
│ Consumer Thread 1│     │ Consumer Thread 2│  (can scale to N)
│ ─ Pop pair      │     │ ─ Pop pair       │
│ ─ Compute TCPA  │     │ ─ Compute TCPA   │
│ ─ Check conflict│     │ ─ Check conflict │
│ ─ Push results  │     │ ─ Push results   │
└──────────────────┘     └──────────────────┘
        │                       │
        └───────────┬───────────┘
                    ▼
        ┌────────────────────────────┐
        │ Lock-Free Result Queue     │
        │ (RQSIZE=1024, C11 atomics) │
        └────────────────────────────┘
                    │
                    ▼
        ┌──────────────────────────────┐
        │ Output Thread                │
        │ ─ Pop conflict results       │
        │ ─ Print alerts & metrics     │
        └──────────────────────────────┘
```

#### Lock-Free Implementation Details

| Component           | Implementation                                 | Benefits                                       |
| ------------------- | ---------------------------------------------- | ---------------------------------------------- |
| **Pair Queue**      | C11 atomic ring buffer (power-of-2 size)       | Zero-copy indices only; no mutex overhead      |
| **Result Queue**    | C11 atomic ring buffer + per-slot ready flags  | Multiple producers (consumers) supported       |
| **Synchronization** | `atomic_load/store` with memory barriers       | Wait-free reads; short nanosleep on contention |
| **Memory Order**    | `memory_order_acquire`, `memory_order_release` | Prevents reordering; ensures visibility        |
| **Scalability**     | O(n) pairs → single producer, N consumers      | Linear speedup with consumer count             |

### Key Algorithms

#### 1. **Trajectory Projection (ENU Coordinates)**

```
Input:  Flight (lat, lon, alt, speed, heading, climb_rate, timestamp)
Output: Projected position at reference time (x, y, z, vx, vy, vz)

Process:
  1. Convert lat/lon → ENU (East, North, Up) using equirectangular approx
  2. Convert speed + heading → velocity vector (vx, vy)
  3. Vertical velocity from climb rate (vz)
  4. Compute dt = t_ref - timestamp
  5. Project: x_ref = x0 + vx*dt, y_ref = y0 + vy*dt, z_ref = z0 + vz*dt
```

#### 2. **Time to Closest Approach (TCPA)**

```
Input:  State1 (pos1, vel1), State2 (pos2, vel2)
Output: TCPA (seconds), distance at CPA (meters), altitude diff at CPA (feet)

Math:
  Relative position: r = pos2 - pos1
  Relative velocity: v = vel2 - vel1
  TCPA = -(r · v) / |v|²    if |v| > ε, else TCPA = 0

  Positions at TCPA:
    p1_cpa = pos1 + vel1 * TCPA
    p2_cpa = pos2 + vel2 * TCPA

  Horizontal distance: dist = |p1_cpa - p2_cpa| (meters)
  Vertical separation: alt_diff = |z1_cpa - z2_cpa| (feet)
```

#### 3. **Conflict Detection**

```
Parameters:
  horiz_thresh_m = 9260    (5 nautical miles)
  vert_thresh_m = 305      (1000 feet)
  horizon_s = 600          (10-minute lookahead)

Conflict = TRUE if:
  ✓ TCPA in [0, horizon_s]        (conflict within lookahead window)
  ✓ dist_at_tcpa ≤ horiz_thresh_m (horizontal separation violated)
  ✓ alt_diff_at_tcpa ≤ vert_thresh_m (vertical separation violated)
```

### Performance Characteristics

| Metric                    | Target                          | Implementation Notes                |
| ------------------------- | ------------------------------- | ----------------------------------- |
| **Pair throughput**       | >10,000 pairs/sec               | Lock-free; minimal CPU cache misses |
| **Latency (per pair)**    | <100 μs                         | Includes TCPA, CPA, conflict check  |
| **Memory (pair queue)**   | ~80 KB (1024 pairs × 2 ints)    | Tiny; fits in L3 cache              |
| **Memory (result queue)** | ~800 KB (1024 × ConflictResult) | Acceptable for batch results        |
| **Thread scalability**    | Linear (1–8 consumers)          | Minimal lock contention             |

### Code Example: Using the Engine

```c
/* Sample flight pair */
Flight flight1 = {
    .lat = 40.6413,
    .lon = -73.8781,
    .alt_m = 3000.0,
    .speed_m_s = 250.0,  /* knots */
    .heading_deg = 90.0, /* East */
    .vertical_rate_m_s = 0.0,
    .timestamp_s = 1000.0
};

Flight flight2 = {
    .lat = 40.6413,
    .lon = -73.6781,
    .alt_m = 3050.0,
    .speed_m_s = 250.0,   /* knots */
    .heading_deg = 270.0, /* West */
    .vertical_rate_m_s = 0.0,
    .timestamp_s = 1000.0
};

/* Compute conflict */
Calculation calc;
calculation_init(&calc, flight1, flight2);
ConflictResult result = compute_conflict(&calc, 9260.0, 305.0, 600.0);

if (result.conflict) {
    printf("CONFLICT: TCPA=%.1f s, dist=%.1f m, alt_diff=%.1f m\n",
           result.tcpa_sec, result.dist_at_tcpa_m, result.alt_diff_at_tcpa_m);
}
```

### Building & Testing

```bash
# Navigate to engine directory
cd src/engine

# Compile with optimizations and pthreads (POSIX/GCC)
gcc -std=c11 -O2 test_engine.c -o test_engine -lpthread

# Compile on Windows (MSYS2 MinGW)
gcc -std=c11 -O2 test_engine.c -o test_engine.exe -lpthread

# Run demonstration
./test_engine

# Expected output:
# [ALERT] Conflict detected: TCPA=XX.X s, horiz=YYY.Y m, vert=ZZ.Z m
# Flight A pos at TCPA: (lat, lon, alt)
# Flight B pos at TCPA: (lat, lon, alt)
```

---

## 📂 Project Structure

```
flight-safety-alert/
├── README.md                      # This file
├── Readme.md                      # Legacy readme (deprecated)
├── pyproject.toml                 # Python project config
├── requirements.txt               # Python dependencies
├── pytest.ini                     # Test configuration
├── makefile                       # Build automation
├── docker-compose.yml             # Docker services (DB, API)
├── Dockerfile                     # Container image
│
├── src/
│   ├── __init__.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── api.py                # Flask/FastAPI endpoints
│   │   ├── api_extensions.py      # Custom request handlers
│   │   ├── alerts.py              # Alert generation logic
│   │   ├── db.py                  # Database connections
│   │   ├── inference.py           # ML model inference
│   │   ├── ingest_worker.py       # Real-time data ingestion
│   │
│   ├── data/
│   │   ├── __init__.py
│   │   ├── aircraft_cache.py      # Aircraft metadata caching
│   │   ├── airports.py            # Airport database
│   │   ├── fetcher.py             # FlightRadar24 / OpenSky API
│   │   ├── metar_client.py        # Weather data integration
│   │   ├── opensky_client.py      # OpenSky Network client
│   │   ├── preprocess.py          # Data cleaning & validation
│   │
│   ├── engine/
│   │   ├── test_engine.c          # ⭐ HIGH-PERFORMANCE conflict detector
│   │   │                           #    Lock-free C11 atomics, pthreads
│   │   │                           #    Producer/Consumer/Output pipeline
│   │   │                           #    TCPA/CPA computation
│   │   │                           #    Conflict detection (5 NM / 1000 ft)
│   │   ├── test_engine.py         # Python reference implementation
│   │   ├── TestData.txt           # Test vectors for validation
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── feature_builder.py     # ML feature engineering
│   │   ├── labeler.py             # Training label generation
│   │   ├── model_utils.py         # Model loading/inference
│   │   ├── predict.py             # Prediction pipeline
│   │   ├── train.py               # Model training (XGBoost, LGBM)
│   │   ├── artifacts/             # Trained models & scalers (PKL, JOBLIB)
│   │
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── balltree_index.py      # Spatial indexing (Ball Tree)
│   │   ├── geo.py                 # Geographic calculations (haversine)
│   │   ├── h3_index.py            # H3 hexagonal grid indexing
│   │   ├── timeutils.py           # Timestamp utilities & conversions
│   │
│   └── web/
│       ├── __init__.py
│       ├── ui.py                  # Flask/FastAPI dashboard backend
│       ├── ui_streamlit.py        # Streamlit interactive dashboard
│
├── tests/
│   ├── __init__.py
│   ├── test_api.py                # API endpoint tests
│   ├── test_calculation.py        # TCPA calculation tests
│   ├── test_feature_builder.py    # Feature engineering tests
│   ├── test_geo.py                # Geospatial utility tests
│   ├── test_opensky_replay.py     # Historical data replay tests
│   ├── test_preprocess.py         # Data preprocessing tests
│   ├── test_timing.py             # Performance benchmarks
│   ├── run_calculation_tests.py   # Standalone calculation suite
│
├── infra/
│   ├── init_db_postgis.sql        # PostgreSQL + PostGIS schema
│   └── mysql-init.sql             # MySQL schema alternative
│
└── sample_data/
    └── sample_flights.csv          # Example flight telemetry (ICAO, callsign, position)
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL 12+ (with PostGIS extension)
- Docker & Docker Compose (optional)
- GCC / Clang (for C engine compilation)

### Installation

```bash
# Clone the repository
git clone https://github.com/Xer0oo7/TheFlightProject.git
cd TheFlightProject/flight-safety-alert

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# or
.venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set up database (Docker)
docker-compose up -d

# Initialize schema
psql -h localhost -U postgres -d flight_safety < infra/init_db_postgis.sql
```

### Running the System

```bash
# Option 1: Python API with demo data
python run_project.py

# Option 2: Streamlit dashboard
streamlit run src/web/ui_streamlit.py

# Option 3: Standalone C engine test
cd src/engine
gcc -std=c11 -O2 test_engine.c -o test_engine -lpthread
./test_engine
```

---

## ⚙️ Configuration

### Environment Variables

```bash
# Data source configuration
OPENSKY_USERNAME=your_username
OPENSKY_PASSWORD=your_password

# Database connection
DATABASE_URL=postgresql://user:pass@localhost/flight_safety
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=flight_safety

# API settings
FLASK_ENV=development
API_PORT=5000

# Conflict thresholds
HORIZONTAL_SEPARATION_NM=5
VERTICAL_SEPARATION_FT=1000
LOOKAHEAD_MINUTES=30
PROXIMITY_FILTER_KM=10

# ML model settings
MODEL_PATH=src/models/artifacts/conflict_model.pkl
CONFIDENCE_THRESHOLD=0.7
```

### Configurable Thresholds

| Parameter            | Default | Description                                        |
| -------------------- | ------- | -------------------------------------------------- |
| `horiz_thresh_m`     | 9260    | Minimum horizontal separation (5 NM)               |
| `vert_thresh_m`      | 305     | Minimum vertical separation (1000 ft)              |
| `horizon_s`          | 600     | Lookahead window (10 minutes in engine, 30+ in ML) |
| `proximity_thresh_m` | 10000   | Proximity filter for candidate pairs (10 km)       |

---

## 📊 Evaluation Metrics

| Metric                  | Definition                          | Target                        |
| ----------------------- | ----------------------------------- | ----------------------------- |
| **Precision**           | (TP) / (TP + FP)                    | >0.95 (minimize false alarms) |
| **Recall**              | (TP) / (TP + FN)                    | >0.90 (catch true conflicts)  |
| **F1 Score**            | Harmonic mean of precision & recall | >0.92                         |
| **Lead Time**           | Minutes of warning before conflict  | >30 min (design goal)         |
| **False Alarm Rate**    | Alerts per flight-hour              | <0.1                          |
| **Calibration (Brier)** | Mean squared error of probability   | <0.05                         |

---

## 🧪 Research Questions

1. **Accuracy:** How precisely can ML models predict conflicts 30+ minutes in advance?
2. **Feature Importance:** Which input features (speed, heading, altitude, trajectory history) most impact prediction?
3. **Hybrid Approach:** Can physics-informed models (kinematic + ML residuals) outperform pure ML?
4. **Scalability:** How does performance degrade with airspace density (100 → 1000+ flights)?
5. **False Alarms:** What confidence threshold minimizes nuisance alerts while maintaining safety?
6. **Generalization:** How do models trained on one airspace generalize to others?

---

## 📈 Expected Outcomes

- ✅ Production-ready conflict detection engine (C, lock-free, real-time)
- ✅ Validated ML models with 30+ minute lookahead
- ✅ Real-time ATC dashboard with alerts & visualizations
- ✅ Historical dataset of 1000+ flight conflicts
- ✅ Research paper on long-range conflict prediction

---

## 🔮 Future Work

| Feature                                        | Priority | Effort    |
| ---------------------------------------------- | -------- | --------- |
| Wind & weather integration                     | High     | Medium    |
| Airspace constraints (SIDs, STARs)             | High     | High      |
| Probabilistic trajectory ensembles             | Medium   | High      |
| Graph Neural Networks (GNN) for multi-aircraft | Medium   | High      |
| ATC-certified UI (EUROCAE standards)           | Medium   | Very High |
| Real-time ADS-B receiver integration           | Low      | Medium    |
| Mobile app for alerts                          | Low      | Medium    |

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Commit changes with clear messages
4. Push to your fork and submit a Pull Request
5. Ensure all tests pass (`pytest`)

---

## 📚 References

- **ADS-B Data:** [FlightRadar24 API](https://flightradar24.com/), [OpenSky Network](https://opensky-network.org/)
- **ATC Standards:** ICAO Annex 11, EUROCAE ED-130
- **Conflict Detection:** Erzberger et al., NASA/TM–2005–213562
- **Spatial Indexing:** Uber's [H3](https://h3geo.org/)

---

## 📄 License

MIT License – see LICENSE file for details.

---

## 📧 Contact & Support

**Project Lead:** Xer0oo7  
**Repository:** https://github.com/Xer0oo7/TheFlightProject  
**Issues:** Please use GitHub Issues for bug reports and feature requests.

---

**Last Updated:** December 2025 | **Status:** Active Development
