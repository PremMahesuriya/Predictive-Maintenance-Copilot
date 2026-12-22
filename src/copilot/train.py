"""Compare three models, pick one on validation data, then score it once on test.

python -m copilot.train          -> uses the real dataset
python -m copilot.train --demo   -> uses demo data
"""
import json
import sys

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score, f1_score, precision_recall_curve,
                             precision_score, recall_score)
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from .config import DATA_CSV, DEMO_CSV, METRICS_FILE, MODEL_FILE, SEED
from .data import load


def candidates(y):
    ratio = (y == 0).sum() / max((y == 1).sum(), 1)  # failures are rare
    return {
        "decision_tree": DecisionTreeClassifier(max_depth=6, min_samples_leaf=5,
                                                class_weight="balanced", random_state=SEED),
        "random_forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                                class_weight="balanced", n_jobs=-1, random_state=SEED),
        "xgboost": XGBClassifier(n_estimators=300, max_depth=5, learning_rate=0.05, subsample=0.9,
                                 scale_pos_weight=ratio, eval_metric="aucpr", random_state=SEED),
    }


def best_threshold(y, p):
    precision, recall, t = precision_recall_curve(y, p)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-9)
    return float(t[np.argmax(f1[:-1])])


def scores(y, p, t):
    hit = p >= t
    return {
        "pr_auc": round(float(average_precision_score(y, p)), 4),
        "f1": round(float(f1_score(y, hit)), 4),
        "precision": round(float(precision_score(y, hit, zero_division=0)), 4),
        "recall": round(float(recall_score(y, hit)), 4),
    }


def holdout(x, y):
    """The same 20% test set for train.py and tune.py."""
    return train_test_split(x, y, test_size=0.2, stratify=y, random_state=SEED)


def train(path, dataset):
    x, y = load(path)
    x_rest, x_test, y_rest, y_test = holdout(x, y)
    x_tr, x_val, y_tr, y_val = train_test_split(x_rest, y_rest, test_size=0.25, stratify=y_rest,
                                                random_state=SEED)
    fitted, validation = {}, {}
    for name, model in candidates(y_tr).items():
        model.fit(x_tr, y_tr)
        p = model.predict_proba(x_val)[:, 1]
        t = best_threshold(y_val, p)
        fitted[name] = (model, t)
        validation[name] = scores(y_val, p, t)
        print(f"{name:14} validation {validation[name]}")

    best = max(validation, key=lambda n: validation[n]["pr_auc"])
    model, threshold = fitted[best]
    test = scores(y_test, model.predict_proba(x_test)[:, 1], threshold)
    print(f"\nBest: {best}  test {test}")

    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump({"name": best, "model": model, "threshold": threshold, "dataset": dataset}, MODEL_FILE)
    METRICS_FILE.write_text(json.dumps({"dataset": dataset, "rows": len(x), "best": best,
                                        "threshold": threshold, "validation": validation,
                                        "test": test}, indent=2))


if __name__ == "__main__":
    demo = "--demo" in sys.argv
    train(DEMO_CSV if demo else DATA_CSV, "demo" if demo else "ai4i2020")
