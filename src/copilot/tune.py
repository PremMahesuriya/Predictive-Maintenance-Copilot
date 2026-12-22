"""Tune the three models with cross-validation, then score the winner on test.

python -m copilot.tune

Everything except the last step uses only the 80% training part:
1. Random search per model (5-fold CV, PR-AUC).
2. Compare tuned and default settings on new folds (5-fold CV, repeated 3 times).
   New folds matter because the search's own best score is too optimistic.
3. Refit the winner on the whole training part and score it on test.
"""
import json
import os

import joblib
import numpy as np
from scipy.stats import loguniform, randint, uniform
from sklearn.base import clone
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, cross_val_predict

from .config import DATA_CSV, METRICS_FILE, MODEL_FILE, SEED
from .data import load
from .train import best_threshold, candidates, holdout, scores

JOBS = max((os.cpu_count() or 2) - 2, 1)  # leave the computer usable


def spaces(y):
    ratio = (y == 0).sum() / max((y == 1).sum(), 1)
    return {
        "decision_tree": {"max_depth": randint(3, 16), "min_samples_leaf": randint(1, 21),
                          "criterion": ["gini", "entropy"], "class_weight": [None, "balanced"],
                          "ccp_alpha": [0, 1e-4, 3e-4, 1e-3]},
        "random_forest": {"max_depth": [None, 8, 12, 16], "min_samples_leaf": randint(1, 9),
                          "max_features": [2, 3, 4, 5, 6], "criterion": ["gini", "entropy"],
                          "class_weight": [None, "balanced", "balanced_subsample"]},
        "xgboost": {"n_estimators": randint(100, 601), "max_depth": randint(3, 9),
                    "learning_rate": loguniform(0.02, 0.2), "subsample": uniform(0.6, 0.4),
                    "colsample_bytree": uniform(0.5, 0.5), "min_child_weight": randint(1, 9),
                    "reg_lambda": loguniform(0.3, 10), "scale_pos_weight": [1, ratio ** 0.5, ratio]},
    }


def folds(seed):
    return StratifiedKFold(5, shuffle=True, random_state=seed)


def evaluate(model, x, y, repeats=3):
    """Mean and spread of the scores. Each fold uses a threshold picked on the other folds."""
    runs, thresholds = [], []
    for seed in range(SEED + 1, SEED + 1 + repeats):
        p = cross_val_predict(model, x, y, cv=folds(seed), method="predict_proba", n_jobs=JOBS)[:, 1]
        thresholds.append(best_threshold(y, p))
        for rest, held in folds(seed).split(x, y):
            t = best_threshold(y.iloc[rest], p[rest])
            runs.append(scores(y.iloc[held], p[held], t))
    mean = {k: round(float(np.mean([r[k] for r in runs])), 4) for k in runs[0]}
    mean["pr_auc_std"] = round(float(np.std([r["pr_auc"] for r in runs])), 4)
    return mean, float(np.median(thresholds))


def tune(path, dataset, n_iter=None, repeats=3):
    n_iter = n_iter or {"decision_tree": 150, "random_forest": 40, "xgboost": 80}
    x, y = load(path)
    x_rest, x_test, y_rest, y_test = holdout(x, y)
    # n_jobs=1 inside each model, because the folds already run in parallel
    models = {f"{n} default": m.set_params(n_jobs=1) if "n_jobs" in m.get_params() else m
              for n, m in candidates(y_rest).items()}
    params = {}
    for name, space in spaces(y_rest).items():
        base = models[f"{name} default"]
        search = RandomizedSearchCV(base, space, n_iter=n_iter[name], scoring="average_precision",
                                    cv=folds(SEED), n_jobs=JOBS, random_state=SEED, refit=False)
        search.fit(x_rest, y_rest)
        params[name] = {k: v.item() if hasattr(v, "item") else v for k, v in search.best_params_.items()}
        models[f"{name} tuned"] = clone(base).set_params(**params[name])

    cv, thresholds = {}, {}
    for label in sorted(models):
        cv[label], thresholds[label] = evaluate(models[label], x_rest, y_rest, repeats)
        print(f"{label:22} cv {cv[label]}", flush=True)

    best = max(cv, key=lambda n: cv[n]["pr_auc"])
    name, threshold = best.split()[0], thresholds[best]
    model = clone(models[best]).fit(x_rest, y_rest)
    test = scores(y_test, model.predict_proba(x_test)[:, 1], threshold)
    print(f"\nBest: {best}  test {test}")

    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump({"name": name, "model": model, "threshold": threshold, "dataset": dataset}, MODEL_FILE)
    METRICS_FILE.write_text(json.dumps({"dataset": dataset, "rows": len(x), "best": best,
                                        "threshold": threshold, "params": params, "cv": cv,
                                        "test": test}, indent=2))


if __name__ == "__main__":
    tune(DATA_CSV, "ai4i2020")
