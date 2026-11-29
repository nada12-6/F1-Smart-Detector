from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes.predict import router as predict_router

app = FastAPI(title="F1 Smart Predictor - ML API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(predict_router)

@app.get("/")
def home():
    return {"message": "ML API is running"}