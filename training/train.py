#!/usr/bin/env python3
"""Обучение Titanic (вариант A) с логированием в MLflow Model Registry."""
from __future__ import annotations

import argparse
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow.models import infer_signature
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["Pclass", "Sex", "Age", "SibSp", "Parch", "Fare"]
DATA = Path(__file__).resolve().parent / "data" / "titanic_train.csv"
REGISTERED_NAME = "titanic-survival"


def prepare(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    data = df[FEATURES + ["Survived"]].copy()
    data["Age"] = data["Age"].fillna(data["Age"].median())
    data["Fare"] = data["Fare"].fillna(data["Fare"].median())
    data = pd.get_dummies(data, columns=["Sex"], drop_first=True)
    y = data.pop("Survived")
    return data.astype(float), y


def build_model(kind: str):
    if kind == "logreg":
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        )
    if kind == "rf":
        return RandomForestClassifier(
            n_estimators=200,
            max_depth=6,
            random_state=42,
            n_jobs=-1,
        )
    raise ValueError(f"unknown model kind: {kind}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["logreg", "rf"], default="logreg")
    ap.add_argument("--tracking-uri", default="http://127.0.0.1:5000")
    ap.add_argument("--experiment", default="titanic-survival")
    args = ap.parse_args()

    mlflow.set_tracking_uri(args.tracking_uri)
    mlflow.set_experiment(args.experiment)

    df = pd.read_csv(DATA)
    X, y = prepare(df)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = build_model(args.model)
    with mlflow.start_run(run_name=args.model) as run:
        mlflow.log_params(
            {
                "model_type": args.model,
                "features": ",".join(FEATURES),
                "test_size": 0.2,
                "random_state": 42,
                "variant": "A",
            }
        )
        if args.model == "rf":
            mlflow.log_params({"n_estimators": 200, "max_depth": 6})
        else:
            mlflow.log_params({"max_iter": 1000, "scaler": "StandardScaler"})

        model.fit(X_train, y_train)
        proba = model.predict_proba(X_test)[:, 1]
        pred = (proba >= 0.5).astype(int)
        metrics = {
            "accuracy": float(accuracy_score(y_test, pred)),
            "roc_auc": float(roc_auc_score(y_test, proba)),
            "f1": float(f1_score(y_test, pred)),
        }
        mlflow.log_metrics(metrics)

        signature = infer_signature(X_train, model.predict_proba(X_train)[:, 1])
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="model",
            registered_model_name=REGISTERED_NAME,
            signature=signature,
            input_example=X_train.head(3),
        )
        print(f"run_id={run.info.run_id}")
        print(f"metrics={metrics}")
        print(f"registered_model={REGISTERED_NAME}")


if __name__ == "__main__":
    main()
