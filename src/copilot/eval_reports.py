"""Check LLM reports by hand: is each claim supported by the passage it cites?

python -m copilot.eval_reports         -> write 30 reports to eval/reports.csv (about 3 LLM calls each)
python -m copilot.eval_reports score   -> add up the columns you filled in

24 cases are real failures from the training data. In the other 6 the passages are swapped for
ones about other equipment, and the report should say that the manuals do not cover it.
"""
import csv
import sys

import httpx
import numpy as np

from .config import DATA_CSV, ROOT, SEED
from .data import RAW, clean_columns
from .manuals import about_mills
from .report import NOT_COVERED, ReportError, build_queries, describe_driver, llm_ready, searchable, write_report

SHEET = ROOT / "eval" / "reports.csv"
KINDS = ("hdf", "pwf", "osf")  # not "twf": the model flags none of the tool wear failures, so they get no report
UNRELATED = ["chiller condenser tube cleaning", "air handling unit filters and dampers", "building control system sensors"]
BY_HAND = ["supported"]  # filled in by a person


def score(rows):
    """Share of claims supported by their passage, and share of uncovered cases that say so."""
    covered = [r for r in rows if r["covered"] == "yes" and r["supported"].strip()]
    claims = sum(int(r["claims"]) for r in covered)
    swapped = [r for r in rows if r["covered"] == "no"]
    return {"reports checked": len(covered), "claims": claims,
            "supported": round(sum(int(r["supported"]) for r in covered) / claims, 2) if claims else None,
            "said so when not covered": f"{sum(r['says_not_covered'] == 'yes' for r in swapped)} of {len(swapped)}"}


def cases(predictor, retriever):
    """(kind, covered, prediction, passages, excerpts): 8 of each failure kind, then 6 with wrong passages."""
    import pandas as pd

    from .data import load
    from .train import holdout

    x, y = load(DATA_CSV)
    rows = holdout(x, y)[2]
    raw = clean_columns(pd.read_csv(DATA_CSV)).loc[rows[rows == 1].index]
    raw = raw[raw[["twf", *KINDS]].sum(axis=1) == 1]
    wrong = retriever.search_many(UNRELATED, allowed=lambda c: not about_mills(c))
    rng = np.random.default_rng(SEED)
    chosen, swapped = [], []
    for kind in KINDS:
        found = []
        for i in rng.permutation(raw.index[raw[kind] == 1]):
            readings = {k: raw.at[i, k] if k == "type" else float(raw.at[i, k]) for k in RAW}
            prediction = predictor.predict(readings)
            if prediction["failure_expected"]:  # the app writes no report otherwise
                found.append((readings, prediction))
            if len(found) == 10:
                break
        for _, p in found[:8]:
            queries = build_queries(p)
            hits = retriever.search_many(queries, allowed=about_mills)
            chosen.append((kind, "yes", p, hits, [retriever.excerpt(c, queries[f[0]]) for c, _, f in hits]))
        swapped += [(kind, "no", p, [(c, s, [n % len(searchable(p))]) for n, (c, s, _) in enumerate(wrong)],
                     [retriever.excerpt(c, UNRELATED[f[0]]) for c, _, f in wrong]) for _, p in found[8:]]
    return chosen + swapped


def write_sheet(path=SHEET):
    from .predict import Predictor
    from .rag import Retriever

    if not llm_ready():
        sys.exit("No LLM is set up. Copy .env.example to .env and fill it in.")
    if path.exists():
        sys.exit(f"{path.relative_to(ROOT)} already exists. Rename or delete it first, so no checking is lost.")
    out = []
    for n, (kind, covered, prediction, hits, excerpts) in enumerate(cases(Predictor(), Retriever(method="embedding")), 1):
        try:
            report, problem = write_report(prediction, hits, excerpts), ""
        except (httpx.HTTPError, ReportError) as e:
            report, problem = "", str(e)
        print(f"{n:2} {kind} {'failed: ' + problem if problem else 'ok'}", flush=True)
        if n == 3 and not any(r["report"] for r in out) and not report:
            sys.exit("The first three reports all failed, so I stopped. Check the settings in .env.")
        out.append({"id": n, "kind": kind, "covered": covered,
                    "readings": "\n".join(map(describe_driver, prediction["drivers"])), "report": report,
                    "passages": "\n\n".join(f"[{i}] {c.source}, {c.section}: {text}"
                                            for i, ((c, *_), text) in enumerate(zip(hits, excerpts), 1)),
                    "problem": problem, "claims": report.count("\n- "),
                    "says_not_covered": "yes" if NOT_COVERED.lower().rstrip(".") in report.lower() else "no",
                    **dict.fromkeys(BY_HAND, "")})
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # -sig, so that Excel reads it correctly
        w = csv.DictWriter(f, out[0].keys())
        w.writeheader()
        w.writerows(out)
    print(f"\nSaved {path.relative_to(ROOT)}. For each covered case, count the checks that their\n"
          "passage really supports and fill in that number. Then run: python -m copilot.eval_reports score")


if __name__ == "__main__":
    if sys.argv[1:] == ["score"]:
        with SHEET.open(newline="", encoding="utf-8-sig") as f:
            for name, value in score(list(csv.DictReader(f))).items():
                print(f"{name}: {value}")
    else:
        write_sheet()
