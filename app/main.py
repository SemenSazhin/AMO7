"""Inference API v4.0 — модель из MLflow Model Registry (alias champion)."""
from __future__ import annotations

import os
from typing import Any

import mlflow
import mlflow.sklearn
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
MODEL_URI = os.getenv("MODEL_URI", "models:/titanic-survival@champion")
VARIANT = "titanic"
APP_VERSION = "v4.0"

mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
MODEL: Any = mlflow.sklearn.load_model(MODEL_URI)

# feature columns from model / training convention
FEATURE_COLUMNS = ["Pclass", "Age", "SibSp", "Parch", "Fare", "Sex_male"]

app = FastAPI(title="Inference API — Titanic (MLflow Registry)", version=APP_VERSION)


class Passenger(BaseModel):
    Pclass: int = Field(..., ge=1, le=3, examples=[3])
    Sex: str = Field(..., examples=["male"])
    Age: float = Field(..., gt=0, examples=[22.0])
    SibSp: int = Field(..., ge=0, examples=[1])
    Parch: int = Field(..., ge=0, examples=[0])
    Fare: float = Field(..., ge=0, examples=[7.25])


def _features(p: Passenger) -> pd.DataFrame:
    # Явный Sex_male: get_dummies на одной строке с drop_first может выкинуть колонку.
    return pd.DataFrame(
        [
            {
                "Pclass": float(p.Pclass),
                "Age": float(p.Age),
                "SibSp": float(p.SibSp),
                "Parch": float(p.Parch),
                "Fare": float(p.Fare),
                "Sex_male": 1.0 if p.Sex.lower() == "male" else 0.0,
            }
        ]
    )[FEATURE_COLUMNS]


def _champion_version() -> str:
    try:
        client = mlflow.tracking.MlflowClient(tracking_uri=MLFLOW_TRACKING_URI)
        # resolve alias
        mv = client.get_model_version_by_alias("titanic-survival", "champion")
        return str(mv.version)
    except Exception:  # noqa: BLE001
        return "unknown"


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "app_version": APP_VERSION,
        "model_uri": MODEL_URI,
        "champion_version": _champion_version(),
        "variant": VARIANT,
    }


@app.post("/infer")
def infer(passenger: Passenger) -> dict:
    """Контракт Lab-07: POST /infer с телом Passenger."""
    X = _features(passenger)
    try:
        proba = float(MODEL.predict_proba(X)[0, 1])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {
        "app_version": APP_VERSION,
        "model_uri": MODEL_URI,
        "champion_version": _champion_version(),
        "variant": VARIANT,
        "survival_probability": round(proba, 4),
        "survived": bool(proba >= 0.5),
    }


# совместимость с lab-06
@app.post("/predict")
def predict(passenger: Passenger) -> dict:
    return infer(passenger)
