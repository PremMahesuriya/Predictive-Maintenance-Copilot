"""Failure probability plus the readings that pushed it up (SHAP)."""
import joblib
import numpy as np
import pandas as pd
import shap

from .config import MODEL_FILE
from .data import FEATURES, add_features


class Predictor:
    def __init__(self, path=MODEL_FILE):
        self.bundle = joblib.load(path)
        self.explainer = shap.TreeExplainer(self.bundle["model"])

    def predict(self, reading, top=3):
        x = add_features(pd.DataFrame([reading]))
        prob = float(self.bundle["model"].predict_proba(x)[0, 1])
        values = np.asarray(self.explainer.shap_values(x))
        # sklearn trees give (rows, features, classes); xgboost gives (rows, features)
        row = values[0, :, 1] if values.ndim == 3 else values[0]
        order = np.argsort(-row)[:top]
        return {
            "model": self.bundle["name"],
            "trained_on": self.bundle["dataset"],
            "probability": round(prob, 4),
            "threshold": round(self.bundle["threshold"], 4),
            "failure_expected": prob >= self.bundle["threshold"],
            "drivers": [{"feature": FEATURES[i], "value": round(float(x.iloc[0, i]), 2),
                         "impact": round(float(row[i]), 4)} for i in order if row[i] > 0],
        }
