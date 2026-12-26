"""python -m copilot.eval_diagnosis   -> do diagnoses cite pages about the right problem?

Uses real failures from the training part of AI4I 2020, never the test set. The dataset says
which kind of failure each one was, and eval/diagnoses.json lists the pages that fit each kind.
"""
import json
from collections import Counter

import numpy as np
import pandas as pd

from .config import DATA_CSV, ROOT
from .data import FEATURES, clean_columns, load
from .manuals import about_mills
from .predict import Predictor, side
from .rag import Retriever
from .report import build_queries
from .train import holdout


def failures(predictor):
    """(failure kind, searches) for every training failure with exactly one known kind."""
    kinds = json.loads((ROOT / "eval" / "diagnoses.json").read_text(encoding="utf-8"))
    x, y = load(DATA_CSV)
    rows = holdout(x, y)[2]
    raw = clean_columns(pd.read_csv(DATA_CSV)).loc[rows[rows == 1].index]
    flags = raw[[k.lower() for k in kinds]]
    raw = raw[flags.sum(axis=1) == 1]
    values = np.asarray(predictor.explainer.shap_values(x.loc[raw.index]))
    values = values[:, :, 1] if values.ndim == 3 else values
    for (_, row), shap_row in zip(raw.iterrows(), values):
        kind = next(k for k in kinds if row[k.lower()] == 1)
        top = [FEATURES[i] for i in np.argsort(-shap_row)[:3] if shap_row[i] > 0]
        drivers = [{"feature": f, "side": side(f, x.at[row.name, f])} for f in top]
        yield kind, tuple(build_queries({"drivers": drivers}))


def score(cases, search):
    """Per kind: share of failures with a right page cited, and share of cited pages that fit."""
    kinds = json.loads((ROOT / "eval" / "diagnoses.json").read_text(encoding="utf-8"))
    result = {}
    for (kind, queries), n in cases.items():
        right = {(f, f"page {p}") for f, pages in kinds[kind]["answers"].items() for p in pages}
        fits = [(c.source, c.section) in right for c, *_ in search(queries)]
        r = result.setdefault(kind, [0, 0, 0])
        r[0] += n
        r[1] += n * any(fits)
        r[2] += n * sum(fits) / max(len(fits), 1)
    return {k: {"failures": n, "hit": round(h / n, 2), "fit": round(f / n, 2)}
            for k, (n, h, f) in sorted(result.items())}


if __name__ == "__main__":
    cases = Counter(failures(Predictor()))
    retriever = Retriever(method="embedding")
    for kind, s in score(cases, lambda q: retriever.search_many(q, allowed=about_mills)).items():
        print(f"{kind}: {s['failures']:3} failures, right page cited: {s['hit']:.2f}, pages that fit: {s['fit']:.2f}")
