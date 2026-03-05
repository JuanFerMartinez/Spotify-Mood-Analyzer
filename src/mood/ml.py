from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.mood.schema import FEATURE_COLUMNS


def build_model(model_type: str) -> Pipeline:
    if model_type == "random_forest":
        return Pipeline(
            steps=[
                (
                    "model",
                    RandomForestClassifier(n_estimators=300, random_state=42),
                )
            ]
        )

    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "model",
                LogisticRegression(max_iter=2000, random_state=42, multi_class="auto"),
            ),
        ]
    )


def train_and_evaluate(
    df: pd.DataFrame, model_type: str = "logreg"
) -> tuple[Pipeline, dict[str, Any], pd.DataFrame]:
    x = df[FEATURE_COLUMNS]
    y = df["mood"]

    stratify = y if y.nunique() > 1 and y.value_counts().min() > 1 else None
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=stratify
    )

    model = build_model(model_type)
    model.fit(x_train, y_train)

    preds = model.predict(x_test)
    accuracy = accuracy_score(y_test, preds)
    report_dict = classification_report(y_test, preds, output_dict=True, zero_division=0)

    report_json: dict[str, Any] = {
        "model_type": model_type,
        "train_size": int(len(x_train)),
        "test_size": int(len(x_test)),
        "accuracy": float(accuracy),
        "classification_report": report_dict,
    }

    report_df = pd.DataFrame(report_dict).transpose().reset_index()
    report_df = report_df.rename(columns={"index": "label"})

    return model, report_json, report_df


def save_model(model: Pipeline, model_path: Path) -> None:
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)


def load_model(model_path: Path) -> Pipeline:
    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found: {model_path}")
    return joblib.load(model_path)
