from typing import Dict, List, Any, Tuple
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException
from src.models.feature_builder import build_pair_features, vectorize_features
from src.app.inference import InferenceEngine

router = APIRouter()


class PairsRequest(BaseModel):
    """Request with enriched states map and pairs to score."""
    enriched: Dict[str, Dict[str, Any]]
    pairs: List[Tuple[str, str]]


class PairsResponse(BaseModel):
    pairs: List[Tuple[str, str]]
    scores: List[float]


@router.post("/predict-pairs", response_model=PairsResponse)
async def predict_pairs(req: PairsRequest):
    try:
        # build features for each pair
        features = []
        for a, b in req.pairs:
            f = build_pair_features((a, b), req.enriched)
            features.append(f)
        scores = InferenceEngine.predict_batch(features)
        return PairsResponse(pairs=req.pairs, scores=scores)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SinglePairRequest(BaseModel):
    flight_1: Dict[str, Any]
    flight_2: Dict[str, Any]


class SinglePairResponse(BaseModel):
    score: float
    features: Dict[str, Any]


@router.post("/predict-single-pair", response_model=SinglePairResponse)
async def predict_single_pair(req: SinglePairRequest):
    try:
        f = build_pair_features((req.flight_1.get('id', 'a'), req.flight_2.get('id', 'b')),
                                {req.flight_1.get('id', 'a'): req.flight_1, req.flight_2.get('id', 'b'): req.flight_2})
        score = InferenceEngine.predict_batch([f])[0]
        return SinglePairResponse(score=score, features=f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
