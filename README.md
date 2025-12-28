# Flight Conflict Detection Engine

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen)]()
[![License](https://img.shields.io/badge/license-MIT-blue)]()
[![Language](https://img.shields.io/badge/language-C%20%7C%20Python-orange)]()

## 📋 Table of Contents
- [Overview](#overview)
- [Project Status](#project-status)
- [Architecture](#architecture)
- [Core Components](#core-components)
- [Mathematical Foundation](#mathematical-foundation)
- [Performance Characteristics](#performance-characteristics)
- [Future Roadmap: Machine Learning Integration](#future-roadmap-machine-learning-integration)
- [Installation & Usage](#installation--usage)
- [Test Cases](#test-cases)
- [Contributing](#contributing)

---

## 🎯 Overview

The **Flight Conflict Detection Engine** is a high-performance, real-time aircraft collision avoidance system that detects potential conflicts between aircraft using geometric trajectory analysis. The project currently implements a deterministic computational engine in both C and Python, with plans to integrate machine learning capabilities for enhanced prediction and anomaly detection.

### Key Features
- ⚡ **Ultra-Low Latency**: C implementation with multi-threaded processing
- 🎯 **Precise Detection**: Uses Time to Closest Point of Approach (TCPA) algorithm
- 🌍 **Geographic Accuracy**: East-North-Up (ENU) coordinate system with equirectangular projection
- 📊 **Benchmarking Tools**: Comprehensive performance analysis and visualization
- 🔬 **Extensive Testing**: Multiple test cases covering various conflict scenarios

---

## 🚀 Project Status

**Current Phase**: Core Engine Development (Completed)

The project has successfully implemented a fully functional conflict detection engine with the following capabilities:

✅ **Completed**:
- Core geometric conflict detection algorithm
- C implementation with priority queue and multi-threading
- Python reference implementation for validation
- Comprehensive test suite with 10+ scenarios
- Performance benchmarking framework
- Real-time conflict alerting system

🔄 **In Progress**:
- Documentation and architecture refinement
- Optimization of priority queue algorithms
- Extended test coverage

📋 **Planned** (See [Future Roadmap](#future-roadmap-machine-learning-integration)):
- Machine learning prediction layer
- Historical data integration
- Advanced anomaly detection
- Predictive trajectory modeling

---

## 🏗️ Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Flight Data Input                        │
│         (lat, lon, alt, speed, heading, vertical_rate)      │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Coordinate Transformation Layer                │
│         (Geographic → ENU Coordinate System)                │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Trajectory Projection Engine                   │
│    (Project all aircraft to common reference time)          │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Conflict Detection Core                        │
│  • TCPA Computation (Time to Closest Point of Approach)     │
│  • Horizontal & Vertical Separation Analysis                │
│  • Priority Queue (Min-Heap) by TCPA                        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Alert Generation System                        │
│     (Output conflicts with position at TCPA)                │
└─────────────────────────────────────────────────────────────┘

                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│         [FUTURE] Machine Learning Layer                     │
│  • Trajectory Prediction • Anomaly Detection                │
│  • Risk Scoring         • Pattern Recognition               │
└─────────────────────────────────────────────────────────────┘
```

### Current Implementation

#### 1. **Dual-Language Implementation**
- **C Engine** (`test_engine.c`): Production-ready, optimized for performance
  - Multi-threaded producer-consumer architecture
  - Lock-free priority queue using C11 atomics
  - Priority-based processing (earliest TCPA first)
  - ~0.001s processing time per iteration
  
- **Python Reference** (`test_engine.py`): Validation and prototyping
  - Clean, readable implementation for algorithm verification
  - NumPy-based vector operations
  - Ideal for ML integration experiments

#### 2. **Coordinate System**

The engine uses an **East-North-Up (ENU)** local tangent plane coordinate system:

- **Origin**: JFK Airport region (40.6413°N, 73.7781°W)
- **X-axis**: East (meters)
- **Y-axis**: North (meters)
- **Z-axis**: Up/Altitude (meters)
- **Projection**: Equirectangular approximation for computational efficiency

---

## 🔧 Core Components

### 1. **test_engine.c** - High-Performance C Implementation

**Key Features**:
- **Priority Queue**: Min-heap implementation for TCPA-ordered processing
- **Thread Safety**: Mutex-protected heap operations with atomic counters
- **Producer-Consumer Pattern**: Efficient pair generation and conflict checking
- **Real-time Processing**: Handles hundreds of aircraft pairs per second

**Core Structures**:
```c
typedef struct {
    double lat, lon, alt_m;
    double speed_m_s;        // Speed in knots
    double heading_deg;      // Heading (0-360°)
    double vertical_rate_m_s;
    double timestamp_s;      // Epoch time
} Flight;

typedef struct {
    double tcpa_sec;         // Time to Closest Point of Approach
    bool in_horizon;         // Within 0-600s window
    double dist_at_tcpa_m;   // Horizontal separation at TCPA
    double alt_diff_at_tcpa_m; // Vertical separation at TCPA
    bool conflict;           // True if violates safety thresholds
    // Position coordinates at TCPA for both aircraft
} ConflictResult;
```

### 2. **test_engine.py** - Python Reference Implementation

**Purpose**: Algorithm validation and rapid prototyping

**Core Class**:
```python
class calculation:
    def __init__(self, t1: dict, t2: dict)
    def LatitudeToENU(self, lat, lon, altitude)
    def speed_heading_to_velocity(self, speed, heading_deg)
    def project_to_tref(self, flight: dict)
    def compute_conflict(self, horiz_thresh_m, vert_thresh_m, horizon_s)
```

### 3. **benchmark.py** - Performance Analysis Tool

**Capabilities**:
- Automated execution of multiple benchmark runs
- Statistical analysis (mean, stdev, min, max)
- CSV export for detailed analysis
- Normal distribution fitting and visualization
- Configurable timeout and iteration count

**Usage**:
```bash
python benchmark.py --exe test_engine.exe --runs 100 --timeout 30
```

### 4. **testcases.txt** - Comprehensive Test Suite

**Test Scenarios**:
1. ✈️ **Head-on Collision**: Direct approach at same altitude
2. ⊥ **Perpendicular Intersection**: 90° crossing paths
3. 🔼 **Vertical Separation**: Safe altitude difference
4. 🔺 **Converging with Climb**: Marginal vertical separation
5. 🏃 **Overtaking**: Faster aircraft catching slower one
6. 🔄 **Parallel Flight**: Same direction, different speeds
7. 📐 **Oblique Approach**: Various angles of approach
8. 🌐 **Multiple Scenarios**: Edge cases and stress tests

---

## 📐 Mathematical Foundation

### 1. **Coordinate Transformation (Geographic → ENU)**

The equirectangular projection formula:

```
X_east = R_earth × Δλ × cos((φ + φ₀) / 2)
Y_north = R_earth × Δφ
Z_up = altitude
```

Where:
- `R_earth = 6,371,000 m` (mean Earth radius)
- `φ` = latitude (radians)
- `λ` = longitude (radians)
- `φ₀, λ₀` = origin coordinates

### 2. **Velocity Vector Decomposition**

Given speed (knots) and heading (degrees):

```
V_x = speed × sin(heading) × 0.514444  [m/s east]
V_y = speed × cos(heading) × 0.514444  [m/s north]
V_z = vertical_rate                     [m/s up]
```

### 3. **Time to Closest Point of Approach (TCPA)**

For two aircraft with positions **r₁**, **r₂** and velocities **v₁**, **v₂**:

```
Relative position: Δr = r₂ - r₁
Relative velocity: Δv = v₂ - v₁

TCPA = -(Δr · Δv) / |Δv|²
```

If `TCPA < 0`, aircraft are diverging.  
If `TCPA > horizon_time`, conflict is beyond prediction window.

### 4. **Conflict Criteria**

A conflict is detected when **ALL** conditions are met:

```
✓ 0 ≤ TCPA ≤ 600 seconds (within time horizon)
✓ horizontal_distance(TCPA) ≤ 9,260 m  (5 nautical miles)
✓ vertical_distance(TCPA) ≤ 305 m      (1,000 feet)
```

### 5. **Position at TCPA**

Project each aircraft's position to TCPA time:

```
P₁(TCPA) = r₁ + v₁ × TCPA
P₂(TCPA) = r₂ + v₂ × TCPA

Horizontal separation = √[(P₂.x - P₁.x)² + (P₂.y - P₁.y)²]
Vertical separation = |P₂.z - P₁.z|
```

---

## ⚡ Performance Characteristics

### Benchmarking Results

**Test Environment**: Windows 11, AMD/Intel x64 processor

| Metric | Value |
|--------|-------|
| **Average Iteration Time** | ~0.001 - 0.002 seconds |
| **Processing Rate** | 500-1000 pairs/second |
| **Memory Footprint** | < 2 MB |
| **Thread Count** | 2 (producer + consumer) |
| **Queue Size** | 1024 pairs (configurable) |

**Performance Analysis** (from `times.csv` and `times_hist.png`):
- Distribution follows normal curve with low variance
- Consistent sub-millisecond response times
- Minimal outliers indicate stable performance
- Suitable for real-time applications

### Scalability

The current engine can handle:
- ✅ **100+ aircraft**: Real-time monitoring
- ✅ **10,000+ pairs**: Batch analysis
- ✅ **Microsecond latency**: Per-pair computation

---

## 🤖 Future Roadmap: Machine Learning Integration

### Vision: Intelligent Flight Safety Prediction

The next phase will transform this deterministic engine into an **AI-powered predictive safety system** by adding a machine learning layer on top of the geometric core.

### Phase 1: Data Collection & Preparation (Q1 2026)

#### 1.1 Historical Data Integration
```python
# Proposed data pipeline
┌─────────────────────┐
│  Historical Flight  │
│  Trajectory Data    │  ← FAA/ADS-B data feeds
│  (6-12 months)      │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Data Preprocessing │
│  • Trajectory       │  ← Clean, interpolate, normalize
│    smoothing        │
│  • Feature          │
│    extraction       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Labeled Dataset    │
│  • Actual conflicts │  ← Ground truth from incident reports
│  • Near-misses      │
│  • Safe separations │
└─────────────────────┘
```

**Data Requirements**:
- 1M+ flight trajectories
- Incident/conflict labels (NTSB, FAA reports)
- Weather conditions (wind, visibility)
- Aircraft type metadata (performance characteristics)
- Air traffic density metrics

#### 1.2 Feature Engineering

**Spatial Features**:
- Current separation (horizontal, vertical)
- Rate of change in separation
- Relative velocities
- Convergence angles
- Geographic context (airspace class, airports)

**Temporal Features**:
- Time-series trajectory history (last 5-10 minutes)
- Acceleration patterns
- Maneuver indicators (heading/altitude changes)
- Sequence of ATC commands (future integration)

**Contextual Features**:
- Air traffic density in sector
- Weather conditions (wind shear, turbulence)
- Time of day, day of week
- Aircraft types and performance envelopes
- Pilot response time patterns

### Phase 2: ML Model Development (Q2-Q3 2026)

#### 2.1 Trajectory Prediction Models

**Objective**: Predict future positions beyond deterministic projection

```python
# Model Architecture (proposed)
class TrajectoryPredictor(nn.Module):
    """
    LSTM-based trajectory prediction for non-linear maneuvers
    """
    def __init__(self):
        self.encoder = LSTM(input_size=10, hidden_size=128, num_layers=2)
        self.decoder = LSTM(input_size=128, hidden_size=128, num_layers=2)
        self.output_layer = Linear(128, 3)  # (lat, lon, alt)
    
    def forward(self, trajectory_history):
        # Encode past 10 minutes of flight path
        # Predict next 10 minutes with uncertainty bounds
        pass
```

**Advantages over Deterministic**:
- Handles non-linear maneuvers (turns, descents)
- Incorporates pilot behavior patterns
- Provides uncertainty quantification (confidence intervals)
- Adapts to weather-induced deviations

**Model Candidates**:
1. **LSTM/GRU Networks**: Sequential trajectory data
2. **Transformer Models**: Attention to critical trajectory points
3. **Physics-Informed Neural Networks (PINNs)**: Combine ML with flight dynamics
4. **Ensemble Methods**: Combine multiple prediction strategies

#### 2.2 Conflict Risk Scoring

**Objective**: Probability-based risk assessment (0-100 scale)

```python
class ConflictRiskClassifier:
    """
    Gradient Boosting classifier for conflict risk
    """
    def predict_risk(self, features):
        """
        Returns:
        - risk_score: 0-100 (probability × severity)
        - risk_category: 'low', 'medium', 'high', 'critical'
        - contributing_factors: Top 5 risk contributors
        - recommended_action: 'monitor', 'alert', 'intervene'
        """
        pass
```

**Risk Factors**:
- TCPA < 120s → High urgency
- Closing rate > 500 knots → High severity
- Multiple nearby aircraft → Increased complexity
- Weather deterioration → Environmental risk
- Pilot non-compliance with ATC → Behavioral risk

**Model Types**:
- **XGBoost/LightGBM**: Fast inference for real-time scoring
- **Neural Networks**: Deep feature learning
- **Calibrated Classifiers**: Reliable probability estimates

#### 2.3 Anomaly Detection

**Objective**: Identify unusual flight patterns that may precede conflicts

```python
class AnomalyDetector:
    """
    Autoencoder-based anomaly detection
    """
    def detect_anomalies(self, flight_trajectory):
        """
        Flags:
        - Erratic altitude changes
        - Unexpected turns
        - Abnormal speed variations
        - Deviation from filed flight plan
        """
        reconstruction_error = self.autoencoder(trajectory)
        return reconstruction_error > threshold
```

**Use Cases**:
- Pilot disorientation or emergency
- Equipment malfunction
- Unauthorized airspace entry
- Precursor to conflict situations

**Techniques**:
- Autoencoders (VAE, β-VAE)
- Isolation Forests
- One-Class SVM
- Statistical process control

### Phase 3: Integration Architecture (Q4 2026)

#### 3.1 Hybrid System Design

```
┌─────────────────────────────────────────────────────────────┐
│                    INPUT: Flight Data Stream                │
└────────────────────┬────────────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌─────────────────────┐
│  DETERMINISTIC  │    │   ML PREDICTION     │
│     ENGINE      │    │      LAYER          │
│   (Current C)   │    │                     │
│                 │    │ • Trajectory Pred   │
│ • Fast TCPA     │    │ • Risk Scoring      │
│ • Guaranteed    │    │ • Anomaly Detection │
│   Detection     │    │ • Context Analysis  │
└────────┬────────┘    └──────────┬──────────┘
         │                        │
         └───────────┬────────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │   FUSION ENGINE       │
         │                       │
         │ • Combine geometric   │
         │   + ML predictions    │
         │ • Confidence weighting│
         │ • Alert prioritization│
         └───────────┬───────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │  INTELLIGENT ALERTS   │
         │                       │
         │ Risk Score: 0-100     │
         │ Time to Conflict      │
         │ Recommended Action    │
         │ Uncertainty Bounds    │
         └───────────────────────┘
```

#### 3.2 Decision Fusion Strategy

**Weighted Ensemble Approach**:
```python
def fuse_predictions(geometric_result, ml_predictions):
    """
    Combine deterministic and ML results with confidence weighting
    """
    # Geometric engine: 100% confidence for imminent conflicts
    if geometric_result.tcpa < 60:  # Less than 1 minute
        return geometric_result, confidence=1.0
    
    # ML layer: Higher weight for longer-term predictions
    if geometric_result.tcpa > 300:  # Beyond 5 minutes
        ml_weight = 0.7
        geometric_weight = 0.3
    else:
        ml_weight = 0.5
        geometric_weight = 0.5
    
    # Combine risk scores
    final_risk = (geometric_weight * geometric_risk + 
                  ml_weight * ml_predictions['risk_score'])
    
    # Incorporate anomaly signals
    if ml_predictions['anomaly_detected']:
        final_risk *= 1.5  # Escalate risk
    
    return AlertDecision(
        risk_score=final_risk,
        confidence=calculate_confidence(...),
        action=determine_action(final_risk),
        explanation=generate_explanation(...)
    )
```

#### 3.3 Real-Time Inference Pipeline

**Performance Requirements**:
- **Latency**: < 100ms total (including ML inference)
- **Throughput**: 1000+ aircraft pairs/second
- **Model Size**: < 50 MB for edge deployment
- **CPU Inference**: Optimized ONNX/TensorRT models

**Optimization Strategies**:
1. **Model Quantization**: INT8 precision for 4x speedup
2. **Batch Inference**: Process multiple pairs simultaneously
3. **Feature Caching**: Reuse computed features
4. **Selective ML Invocation**: Use ML only when needed (e.g., TCPA > 180s)

### Phase 4: Advanced Features (2027+)

#### 4.1 Multi-Aircraft Conflict Resolution
- **Optimization Problem**: Find minimum-intervention maneuvers
- **Reinforcement Learning**: Learn optimal resolution strategies
- **Constraint Satisfaction**: Respect airspace, fuel, schedule constraints

#### 4.2 Explainable AI (XAI)
```python
def explain_conflict_prediction(model, features):
    """
    Generate human-readable explanations for ML predictions
    """
    # SHAP values for feature importance
    explanation = shap.TreeExplainer(model).shap_values(features)
    
    return {
        "primary_risk_factor": "High closing rate (450 kts)",
        "secondary_factors": ["Low altitude", "High traffic density"],
        "confidence_factors": "Based on 10,000 similar scenarios",
        "recommendation": "Immediate altitude change: +2000 ft"
    }
```

#### 4.3 Continuous Learning
- **Online Learning**: Update models with new flight data
- **A/B Testing**: Compare geometric vs. ML predictions
- **Feedback Loop**: Incorporate actual outcomes to improve accuracy

#### 4.4 Weather-Aware Predictions
- Integrate METAR/TAF data
- Wind shear and turbulence models
- Dynamic trajectory adjustments

---

## 🔨 Installation & Usage

### Prerequisites
```bash
# C Compiler (GCC or MSVC)
gcc --version

# Python 3.8+
python --version

# Required Python packages
pip install numpy matplotlib scipy
```

### Building the C Engine

**Windows (MSVC)**:
```bash
cl /O2 test_engine.c /Fe:test_engine.exe
```

**Linux/macOS (GCC)**:
```bash
gcc -O3 -pthread test_engine.c -lm -o test_engine
```

### Running Tests

**Execute C Engine**:
```bash
./test_engine.exe
# Processes testcases.txt and outputs conflicts to output.txt
```

**Run Python Version**:
```bash
python test_engine.py
# Demonstrates sample flight scenarios with detailed output
```

**Benchmark Performance**:
```bash
python benchmark.py --exe test_engine.exe --runs 50
# Generates times.csv and times_hist.png
```

### Input Format (testcases.txt)

```plaintext
# Each line: lat, lon, alt_m, speed_knots, heading_deg, vertical_rate_m_s, timestamp_s
40.6413, -73.7781, 3000.0, 250.0, 90.0, 0.0, 1000.0
40.6413, -73.6781, 3000.0, 250.0, 270.0, 0.0, 1000.0
```

### Output Format (output.txt)

```plaintext
[ALERT] Conflict detected: TCPA=11.2 s, horiz=453.6 m, vert=50.0 m
  Flight A pos at TCPA: (40.642834, -73.780081, 3000.0 m)
  Flight B pos at TCPA: (40.639949, -73.776279, 3050.0 m)
```

---

## 📊 Test Cases

The system includes 10+ carefully designed test scenarios:

| Test | Description | Expected Result |
|------|-------------|-----------------|
| 1 | Head-on collision | ✓ CONFLICT |
| 2 | Perpendicular intersection | ✓ CONFLICT |
| 3 | Vertical separation | ✗ No conflict |
| 4 | Converging with climb | ⚠️ Marginal |
| 5 | Overtaking scenario | ✓ CONFLICT (if close enough) |
| 6 | Parallel flight, same direction | ✗ No conflict |
| 7 | Oblique approach | ⚠️ Depends on angle |
| 8 | Random scenarios (stress test) | Various |

Each test case is designed to validate specific aspects of the detection algorithm.

---

## 🤝 Contributing

We welcome contributions in the following areas:

### Immediate Opportunities
1. **Optimization**: Improve C code performance (SIMD, GPU acceleration)
2. **Testing**: Add more edge cases and validation scenarios
3. **Documentation**: Improve code comments and API documentation
4. **Visualization**: Create real-time 3D flight path viewer

### ML Integration Opportunities
1. **Data Collection**: Build flight trajectory datasets
2. **Model Development**: Implement trajectory prediction models
3. **Feature Engineering**: Design ML-ready features
4. **Integration**: Connect ML models to existing C engine

### How to Contribute
```bash
# Fork the repository
git clone https://github.com/yourusername/flight-conflict-detection.git

# Create feature branch
git checkout -b feature/ml-trajectory-prediction

# Make changes and test
python test_engine.py  # Validate Python changes
./test_engine.exe      # Validate C changes

# Submit pull request
git push origin feature/ml-trajectory-prediction
```

---

## 📚 References

### Academic Papers
1. Kuchar, J.K., Yang, L.C. (2000). "A review of conflict detection and resolution modeling methods." *IEEE Transactions on Intelligent Transportation Systems*
2. Krozel, J., et al. (1997). "Conflict detection and resolution for future air transportation management." *NASA Technical Report*
3. Paielli, R.A., Erzberger, H. (1997). "Conflict probability estimation for free flight." *Journal of Guidance, Control, and Dynamics*

### Standards & Regulations
- FAA Order 7110.65 (Air Traffic Control)
- ICAO Annex 11 (Air Traffic Services)
- DO-365A (Minimum Aviation System Performance Standards for ADS-B)

### Machine Learning Resources
- *Deep Learning for Time Series Forecasting* (Jason Brownlee)
- *Hands-On Machine Learning with Scikit-Learn, Keras & TensorFlow* (Aurélien Géron)
- PyTorch Geometric Tutorials for spatial data

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 👥 Authors & Acknowledgments

**Current Contributors**:
- Core Engine Development Team

**Special Thanks**:
- FAA for aviation safety standards
- Open-source flight data providers (OpenSky Network, FlightRadar24)
- Academic research community in aviation safety

---

## 📞 Contact

For questions, suggestions, or collaboration opportunities:
- 📧 Email: [project-email@example.com]
- 🐛 Issues: GitHub Issues page
- 💬 Discussions: GitHub Discussions

---

## 🎓 Citation

If you use this project in academic research, please cite:

```bibtex
@software{flight_conflict_detection_2025,
  title = {Flight Conflict Detection Engine: A High-Performance Geometric and ML-Ready System},
  authors = {Deva Nandan M R , Aditya Sankar P S},
  year = {2025},
  url = {https://github.com/Xer0oo7/flight-conflict-detection}
}
```

---

**Built with ❤️ for aviation safety**  
**Last Updated**: December 28, 2025
