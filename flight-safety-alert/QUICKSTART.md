# Quick Start Guide

## 🚀 Get Running in 5 Minutes

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to project directory
cd flight-safety-alert

# Start all services
docker-compose up --build

# Wait for MySQL to initialize (~15 seconds)
# Access:
# - API docs: http://localhost:8000/docs
# - API: http://localhost:8000
# - Streamlit UI: http://localhost:8501
```

That's it! The system is now running.

### Option 2: Local Development

```bash
# Install Python 3.10+
# Navigate to project directory
cd flight-safety-alert

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start MySQL in Docker (if you have Docker)
docker run -d \
  -e MYSQL_ROOT_PASSWORD=rootpassword \
  -e MYSQL_DATABASE=flight_db \
  -e MYSQL_USER=flightuser \
  -e MYSQL_PASSWORD=flightpass \
  -p 3306:3306 \
  mysql:8.0

# Train the model
python src/models/train.py

# Start API (in one terminal)
python -m uvicorn src.app.api:app --host 127.0.0.1 --port 8000 --reload

# Start Streamlit UI (in another terminal)
streamlit run src/web/ui.py
```

## 📋 Common Tasks

### Train the Model

```bash
# Using Docker
docker-compose exec api python src/models/train.py

# Locally
python src/models/train.py
```

Output will show:
- Training progress
- Model metrics (Accuracy, ROC-AUC, etc.)
- Feature importance scores
- Model saved to `src/models/artifacts/model.joblib`

### Run Tests

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=src --cov-report=html

# Specific test file
pytest tests/test_geo.py -v
```

### Check Code Quality

```bash
# Lint check
flake8 src tests --max-line-length=120

# Format code
black src tests --line-length=120
isort src tests --profile black
```

### Make Prediction

#### Via API

```bash
# Using curl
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

#### Via Python

```python
from src.app.inference import predict_pair

flight_1 = {
    "lat": 40.7128, "lon": -74.0060,
    "alt_m": 10668, "speed_m_s": 250.0,
    "heading": 180.0, "timestamp_iso": "2025-12-03T10:30:00Z"
}

flight_2 = {
    "lat": 40.7200, "lon": -74.0100,
    "alt_m": 10700, "speed_m_s": 240.0,
    "heading": 270.0, "timestamp_iso": "2025-12-03T10:30:00Z"
}

risk_probability = predict_pair(flight_1, flight_2)
print(f"Risk: {risk_probability:.2%}")
```

## 🔍 Check System Status

```bash
# API health
curl http://localhost:8000/health

# Docker logs
docker-compose logs -f api

# Or visit Streamlit UI System Status page
```

## 📊 Sample Data

Sample flight data is in `sample_data/sample_flights.csv`:

```csv
flight_id,timestamp_iso,lat,lon,alt_m,speed_m_s,heading,origin,destination,lat1,lon1,alt_m1,speed_m_s1,heading1,lat2,lon2,alt_m2,speed_m_s2,heading2,close_approach
AA001,2025-12-03T10:00:00Z,40.7128,-74.0060,10668,250.0,180.0,JFK,LAX,...,0
UA002,2025-12-03T10:05:00Z,41.9742,-87.9073,9144,240.0,90.0,ORD,MIA,...,0
...
```

## 🛑 Troubleshooting

### "Connection refused" to API

```bash
# Check if API is running
curl http://localhost:8000/health

# If not running with Docker:
docker-compose logs api

# Restart:
docker-compose restart api
```

### "Model not found" error

```bash
# Train the model first
docker-compose exec api python src/models/train.py

# Or locally:
python src/models/train.py
```

### MySQL won't start

```bash
# Check MySQL logs
docker-compose logs mysql

# Wait longer for initialization (up to 30 seconds)
# Or manually initialize:
docker-compose exec mysql mysql -u root -prootpassword < infra/mysql-init.sql
```

### Port already in use

```bash
# Find what's using port 8000
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Change in docker-compose.yml:
# ports:
#   - "8080:8000"  # Use 8080 instead
```

## 📚 Next Steps

1. **Read the full README**: `README.md` for architecture and features
2. **Check the Contributing guide**: `CONTRIBUTING.md` for development
3. **Explore the code**: Start in `src/app/api.py` for entry point
4. **Run tests**: `pytest tests/ -v` to see test examples

## 🚀 Deployment

For production deployment:

1. Build Docker image: `docker build -t flight-safety-alert:latest .`
2. Set production environment variables
3. Use container orchestration (Kubernetes, etc.)
4. Set up monitoring and alerting
5. Configure persistent storage for logs

## 📖 API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation (Swagger UI).

Or check `http://localhost:8000/redoc` for alternative documentation.

## 💡 Tips

- Use `make help` to see all available commands
- Check logs with `docker-compose logs -f`
- Monitor performance with `docker stats`
- Use `.env` file for environment variables locally

Enjoy! 🎉
