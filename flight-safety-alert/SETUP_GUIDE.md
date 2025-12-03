# Flight Safety Alert - Complete Setup & Run Guide

## 📋 What's Included

A complete, production-ready ML + API project for predicting aircraft collision risks:
- **Machine Learning Model**: RandomForest binary classifier
- **REST API**: FastAPI with OpenAPI documentation
- **Web UI**: Streamlit dashboard for interactive predictions
- **Database**: MySQL backend with proper schema
- **Tests**: Comprehensive pytest suite with fixtures
- **Infrastructure**: Docker + Docker Compose for easy deployment
- **CI/CD**: GitHub Actions workflow for testing & building

## 🎯 Quick Start (2 Options)

### Option A: Docker Compose (Easiest) ⭐

```bash
# One command to start everything
docker-compose up --build

# Wait 15-20 seconds for MySQL to initialize
# Access:
#   API Docs: http://localhost:8000/docs
#   API: http://localhost:8000
#   Streamlit: http://localhost:8501
```

**That's it!** The system is fully operational.

### Option B: Local Development

```bash
# Prerequisites: Python 3.10+, MySQL running

# 1. Create environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start API (Terminal 1)
python -m uvicorn src.app.api:app --host 127.0.0.1 --port 8000 --reload

# 4. Start Streamlit (Terminal 2)
streamlit run src/web/ui.py

# 5. Train model (Terminal 3)
python src/models/train.py
```

## 📚 Complete File Structure

```
flight-safety-alert/
├── 📘 README.md              # Full documentation
├── ⚡ QUICKSTART.md          # 5-minute guide
├── 🤝 CONTRIBUTING.md        # Development guidelines
├── 📋 PROJECT_SUMMARY.md     # Implementation details
├── 📄 LICENSE                # MIT License
│
├── 🐳 docker-compose.yml     # Multi-container setup
├── 🐳 Dockerfile             # API container image
├── ⚙️ makefile               # Development commands
│
├── 📦 requirements.txt       # Python dependencies (14 packages)
├── 🔧 pyproject.toml         # Project configuration
├── .env.example              # Environment variables template
├── .gitignore                # Git ignore rules
│
├── src/
│   ├── app/
│   │   ├── api.py           # FastAPI endpoints
│   │   ├── inference.py     # Model prediction engine
│   │   └── db.py            # Database ORM layer
│   ├── data/
│   │   ├── fetcher.py       # Data loading (CSV/API)
│   │   └── preprocess.py    # Feature engineering
│   ├── models/
│   │   ├── train.py         # Training pipeline
│   │   ├── predict.py       # CLI prediction
│   │   ├── model_utils.py   # Model I/O & metrics
│   │   └── artifacts/       # Model storage
│   ├── utils/
│   │   ├── geo.py           # Geographic calculations
│   │   └── timeutils.py     # Time utilities
│   └── web/
│       └── ui.py            # Streamlit dashboard
│
├── tests/
│   ├── test_preprocess.py   # Feature tests
│   ├── test_geo.py          # Geo function tests
│   └── test_api.py          # API endpoint tests
│
├── sample_data/
│   └── sample_flights.csv   # 8 sample flight pairs
│
├── infra/
│   └── mysql-init.sql       # Database schema
│
└── .github/
    └── workflows/
        └── ci.yml           # GitHub Actions CI/CD
```

## 🚀 Core Commands

```bash
# Development
make help              # Show all commands
make install           # Install dependencies
make test              # Run test suite (with coverage)
make lint              # Check code quality
make format            # Auto-format code
make train             # Train ML model
make clean             # Clean cache/artifacts

# Docker
make docker-up         # Start containers
make docker-down       # Stop containers
make docker-logs       # View logs

# Local servers
make api               # Run API locally
make ui                # Run Streamlit UI locally
```

## 📖 API Usage Examples

### Example 1: Health Check

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "model_loaded": true,
  "database_healthy": true
}
```

### Example 2: Predict Collision Risk

```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "flight_1": {
      "flight_id": "AA123",
      "timestamp_iso": "2025-12-03T10:30:00Z",
      "lat": 40.7128,
      "lon": -74.0060,
      "alt_m": 10668,
      "speed_m_s": 250.0,
      "heading": 180.0
    },
    "flight_2": {
      "flight_id": "UA456",
      "timestamp_iso": "2025-12-03T10:30:00Z",
      "lat": 40.7200,
      "lon": -74.0100,
      "alt_m": 10700,
      "speed_m_s": 240.0,
      "heading": 270.0
    }
  }'
```

Response:
```json
{
  "risk_probability": 0.72,
  "recommended_action": "monitor",
  "flight_1_id": "AA123",
  "flight_2_id": "UA456",
  "distance_km": 0.85,
  "altitude_diff_m": 32,
  "confidence": 1.0
}
```

### Example 3: Using Python Client

```python
import requests

flight_1 = {
    "flight_id": "AA123",
    "timestamp_iso": "2025-12-03T10:30:00Z",
    "lat": 40.7128,
    "lon": -74.0060,
    "alt_m": 10668,
    "speed_m_s": 250.0,
    "heading": 180.0
}

flight_2 = {
    "flight_id": "UA456",
    "timestamp_iso": "2025-12-03T10:30:00Z",
    "lat": 40.7200,
    "lon": -74.0100,
    "alt_m": 10700,
    "speed_m_s": 240.0,
    "heading": 270.0
}

response = requests.post(
    "http://localhost:8000/predict",
    json={"flight_1": flight_1, "flight_2": flight_2}
)

result = response.json()
print(f"Risk: {result['risk_probability']:.2%}")
print(f"Action: {result['recommended_action']}")
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=src --cov-report=html

# Run specific test file
pytest tests/test_geo.py -v

# Run specific test function
pytest tests/test_api.py::test_health_endpoint -v

# Coverage report opens in browser
open htmlcov/index.html
```

## 🔄 Model Training

```bash
# Train on sample data
python src/models/train.py

# Output shows:
# - Training progress
# - Accuracy, ROC-AUC, Precision, Recall
# - Confusion matrix
# - Feature importance
# - Model saved to: src/models/artifacts/model.joblib

# Training takes ~10 seconds on sample data
```

## 🎨 Streamlit Web UI

Access at `http://localhost:8501`:

### Features:
1. **Real-time Prediction**
   - Input two flight states
   - Get instant risk assessment
   - Visual risk indicators

2. **Batch Analysis**
   - Upload CSV with flight pairs
   - Analyze multiple pairs at once
   - Get statistics summary

3. **System Status**
   - Check API, model, database health
   - Monitor operational status

## 🗄️ Database

### Schema
- `flights`: Raw flight data
- `flight_predictions`: Prediction audit trail
- `alerts`: Alert log

### Connection
```
Host: localhost
Port: 3306
User: flightuser
Password: flightpass
Database: flight_db
```

### Access
```bash
# Using Docker
docker-compose exec mysql mysql -u flightuser -pflightpass flight_db

# Query example
SELECT * FROM flights LIMIT 10;
```

## 📊 Feature Engineering

The model uses 5 features:

1. **Distance (km)**: Great-circle distance between aircraft
2. **Altitude Difference (m)**: |alt1 - alt2|
3. **Speed Difference (m/s)**: |speed1 - speed2|
4. **Heading Difference (°)**: Smallest angle between headings
5. **Time-to-Conflict (s)**: Estimated collision time (max 1800s)

## 🎯 Model Details

- **Algorithm**: RandomForestClassifier
- **Classes**: 2 (0=safe, 1=at-risk)
- **Features**: 5 engineered features
- **Training**: 80/20 train/test split
- **Trees**: 100 estimators
- **Max Depth**: 10 levels

## 🔒 Environment Variables

```bash
# Copy .env.example to .env and customize
cp .env.example .env

# Key variables
DATABASE_URL=mysql://user:pass@host:port/db
API_HOST=0.0.0.0
API_PORT=8000
MODEL_PATH=src/models/artifacts/model.joblib
LOG_LEVEL=INFO
```

## ⚠️ Troubleshooting

### API Won't Start
```bash
# Check port is available
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Use different port
docker-compose.yml: change 8000:8000 to 8080:8000
```

### MySQL Connection Error
```bash
# Check MySQL is running
docker-compose ps

# Wait longer (can take 30s to start)
docker-compose logs mysql

# Reinitialize
docker-compose restart mysql
docker-compose exec mysql mysql -u root -prootpassword < infra/mysql-init.sql
```

### Model Not Found
```bash
# Train the model
python src/models/train.py

# Or from Docker
docker-compose exec api python src/models/train.py
```

### Port Already in Use
```bash
# Option 1: Stop the conflicting service
docker-compose down

# Option 2: Change ports in docker-compose.yml
# Option 3: Kill the process using the port
kill -9 <PID>  # macOS/Linux
taskkill /PID <PID> /F  # Windows
```

## 📈 Performance

### Local Machine
- API startup: ~2 seconds
- Prediction latency: ~50ms (after model loaded)
- Training time: ~10 seconds (sample data)

### With Docker
- Container startup: ~5-10 seconds
- MySQL init: ~15-20 seconds
- Same prediction latency once running

## 🌐 Deployment

### Docker Hub
```bash
docker build -t myrepo/flight-safety-alert:latest .
docker push myrepo/flight-safety-alert:latest
```

### Kubernetes
```bash
kubectl apply -f k8s-manifest.yaml  # (not included, but framework is ready)
```

### Cloud Platforms
- **AWS**: ECS, Lambda, RDS
- **Azure**: Container Instances, App Service, Azure SQL
- **GCP**: Cloud Run, Cloud SQL

## 📝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/name`
3. Make changes, add tests
4. Run: `pytest tests/ -v --cov=src`
5. Run: `flake8 src tests --max-line-length=120`
6. Push and create Pull Request

See `CONTRIBUTING.md` for detailed guidelines.

## 📚 Documentation

- **README.md**: Full architecture & API details
- **QUICKSTART.md**: 5-minute getting started
- **CONTRIBUTING.md**: Development setup
- **PROJECT_SUMMARY.md**: Implementation checklist
- **API Docs**: http://localhost:8000/docs (Swagger UI)

## 🔐 Security Notes

⚠️ **Sample Configuration - Not Production Ready**

For production:
- Change default passwords
- Use environment secrets
- Enable HTTPS/TLS
- Add authentication/authorization
- Implement rate limiting
- Set up monitoring & alerts
- Use managed databases
- Configure network policies

## 📄 License

MIT License - See LICENSE file

## 🙋 Support

- Check README.md for architecture questions
- See QUICKSTART.md for setup help
- Review test files (`tests/`) for code examples
- Check existing GitHub issues

## 🎉 You're All Set!

Everything is ready to go. Start with:

```bash
docker-compose up --build
```

Then visit:
- **API Docs**: http://localhost:8000/docs
- **UI**: http://localhost:8501
- **API**: http://localhost:8000/predict

Happy predicting! ✈️
