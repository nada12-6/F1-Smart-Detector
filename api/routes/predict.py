from fastapi import APIRouter, HTTPException
from api.schema import PredictRequest, DriverPrediction
from src.models.prediction_service import PredictionService

router = APIRouter()

service = PredictionService()


@router.post("/predict", response_model=list[DriverPrediction])
def predict(request: PredictRequest):

    try:
        return service.predict(
            request.race_id,
            request.model
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )