"""Failure probability plus the readings that pushed it up (SHAP)."""
import joblib
import numpy as np
import pandas as pd
import shap

from .config import MODEL_FILE
from .data import FEATURES, add_features

# Middle value of each reading among the training rows without a failure
MIDDLE = {"air_temperature": 300.0, "process_temperature": 310.0, "rotational_speed": 1507.0, "torque": 39.8,
          "tool_wear": 106.0, "temp_diff": 9.8, "power_w": 6244.0, "strain": 3948.0}

# Minutes of wear after which the tool is due for replacement. All 36 tool wear failures in the training
# rows came at 203 minutes or later, but the model finds only 2 of them, so this is a separate rule.
TOOL_LIMIT = 200


def side(feature, value):
    """Whether a reading is low or high. The same reading can call for opposite advice."""
    if feature not in MIDDLE:
        return None
    return "low" if value < MIDDLE[feature] else "high"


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
            "tool_due": reading["tool_wear"] >= TOOL_LIMIT,
            "tool_limit": TOOL_LIMIT,
            "drivers": [{"feature": FEATURES[i], "value": round(float(x.iloc[0, i]), 2),
                         "side": side(FEATURES[i], float(x.iloc[0, i])),
                         "impact": round(float(row[i]), 4)} for i in order if row[i] > 0],
        }
