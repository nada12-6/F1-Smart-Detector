from pydantic import BaseModel

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
from typing import Literal

class PredictRequest(BaseModel):
    race_id: int
    model: Literal["random_forest", "xgboost"]


class DriverPrediction(BaseModel):
    race_id: int
    driver_id: int
    constructor_id: int
    proba_top3: float