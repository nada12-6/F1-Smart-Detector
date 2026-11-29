import logging
import subprocess
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from api.schema import PredictRequest, DriverPrediction
from src.models.prediction_service import PredictionService
from src.models.refresh_upcoming_race import refresh

router = APIRouter()

service = PredictionService()
refresh_lock = Lock()
logger = logging.getLogger(__name__)


@router.post("/upcoming-race/refresh")
def refresh_upcoming_race(request: Request):
    if request.headers.get("content-type") != "application/json":
        raise HTTPException(status_code=415, detail="Format de requête invalide.")
    if not refresh_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Une actualisation est déjà en cours.")
    try:
        return refresh()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        logger.warning("Upcoming race refresh failed: %s", error)
        raise HTTPException(
            status_code=502, detail="Les données du prochain GP sont temporairement indisponibles."
        ) from error
    finally:
        refresh_lock.release()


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
