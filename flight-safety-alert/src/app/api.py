"""FastAPI application with REST endpoints for flight safety predictions."""

import logging
from typing import Optional
from datetime import datetime
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.app.db import get_db, Flight, init_db, health_check
from src.app.inference import InferenceEngine, predict_pair
from src.utils.geo import great_circle_distance

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Flight Safety Alert API",
    description="ML-based system to predict potential aircraft close approaches",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database and load model on startup."""
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

    InferenceEngine.load_model()

# Include extension router (predict-pairs, predict-single-pair)
try:
    from src.app.api_extensions import router as ext_router
    app.include_router(ext_router)
except Exception:
    logger.debug("Optional API extensions not available")


# Pydantic models
class FlightState(BaseModel):
    """Single flight state."""
    flight_id: str = Field(..., example="AA123")
    timestamp_iso: str = Field(..., example="2025-12-03T10:30:00Z")
    lat: float = Field(..., ge=-90, le=90, example=40.7128)
    lon: float = Field(..., ge=-180, le=180, example=-74.0060)
    alt_m: int = Field(..., ge=0, example=10668)
    speed_m_s: float = Field(..., ge=0, example=250.0)
    heading: float = Field(..., ge=0, le=360, example=180.0)


class PredictionRequest(BaseModel):
    """Prediction request for a pair of flights."""
    flight_1: FlightState
    flight_2: FlightState


class PredictionResponse(BaseModel):
    """Prediction response."""
    risk_probability: float = Field(..., ge=0, le=1, example=0.72)
    recommended_action: str = Field(..., example="monitor")
    flight_1_id: str
    flight_2_id: str
    distance_km: float
    altitude_diff_m: int
    confidence: float = Field(default=1.0, ge=0, le=1)


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    model_loaded: bool
    database_healthy: bool


# Helper functions
def get_recommended_action(risk_prob: float, alt_diff: int, distance: float) -> str:
    """
    Determine recommended action based on risk probability and flight parameters.

    Args:
        risk_prob: Risk probability (0-1)
        alt_diff: Altitude difference in meters
        distance: Distance in kilometers

    Returns:
        Recommended action string
    """
    if risk_prob > 0.8:
        return "immediate-alert"
    elif risk_prob > 0.6:
        if alt_diff < 300:
            return "advise-descend" if alt_diff >= 0 else "advise-climb"
        return "monitor"
    elif risk_prob > 0.4:
        return "monitor"
    else:
        return "clear"


# API Endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check_endpoint():
    """Health check endpoint."""
    db_healthy = health_check()
    model_healthy = InferenceEngine.is_healthy()

    status = "healthy" if (db_healthy and model_healthy) else "degraded"

    return HealthResponse(
        status=status,
        model_loaded=model_healthy,
        database_healthy=db_healthy
    )


@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    """
    Predict risk of close approach for a pair of flights.

    Returns:
        - risk_probability: 0-1, higher means more risk
        - recommended_action: 'clear', 'monitor', 'advise-climb', 'advise-descend', 'immediate-alert'
    """
    try:
        # Convert Pydantic models to dicts for feature extraction
        f1_dict = {
            "lat": request.flight_1.lat,
            "lon": request.flight_1.lon,
            "alt_m": request.flight_1.alt_m,
            "speed_m_s": request.flight_1.speed_m_s,
            "heading": request.flight_1.heading,
            "timestamp_iso": request.flight_1.timestamp_iso
        }

        f2_dict = {
            "lat": request.flight_2.lat,
            "lon": request.flight_2.lon,
            "alt_m": request.flight_2.alt_m,
            "speed_m_s": request.flight_2.speed_m_s,
            "heading": request.flight_2.heading,
            "timestamp_iso": request.flight_2.timestamp_iso
        }

        # Get prediction
        risk_prob, confidence = InferenceEngine.predict_pair(f1_dict, f2_dict)

        # Calculate distance and altitude difference
        distance = great_circle_distance(
            request.flight_1.lat, request.flight_1.lon,
            request.flight_2.lat, request.flight_2.lon
        )
        alt_diff = request.flight_2.alt_m - request.flight_1.alt_m

        # Get recommended action
        action = get_recommended_action(risk_prob, alt_diff, distance)

        return PredictionResponse(
            risk_probability=risk_prob,
            recommended_action=action,
            flight_1_id=request.flight_1.flight_id,
            flight_2_id=request.flight_2.flight_id,
            distance_km=distance,
            altitude_diff_m=alt_diff,
            confidence=confidence
        )

    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Flight Safety Alert API",
        "version": "0.1.0",
        "docs": "/docs",
        "endpoints": {
            "health": "/health",
            "predict": "/predict"
        }
    }


# Logging setup
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
