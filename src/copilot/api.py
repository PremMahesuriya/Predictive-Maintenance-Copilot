"""uvicorn copilot.api:app --app-dir src --reload   then open /docs"""
import json
import logging
from contextlib import asynccontextmanager
from functools import lru_cache
from threading import Lock, Thread
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import DASHBOARD, METRICS_FILE, MODEL_FILE
from .manuals import about_mills, describe
from .predict import Predictor
from .rag import Retriever
from .report import ReportError, build_queries, llm_ready, searchable, template, write_report

loading = Lock()


def load_early():
    """Load the slow parts before anyone asks. If something is missing, the endpoint explains it."""
    for part in (predictor, retriever):
        try:
            part()
        except Exception:
            pass


@asynccontextmanager
async def lifespan(app):
    Thread(target=load_early, daemon=True).start()
    yield


app = FastAPI(title="Predictive Maintenance Copilot", lifespan=lifespan)


class Reading(BaseModel):
    type: Literal["L", "M", "H"] = "L"
    air_temperature: float = Field(302.0, gt=250, lt=350, description="Kelvin")
    process_temperature: float = Field(310.0, gt=250, lt=400, description="Kelvin")
    rotational_speed: float = Field(1300, gt=0, lt=5000, description="rpm")
    torque: float = Field(60, ge=0, lt=200, description="Nm")
    tool_wear: float = Field(210, ge=0, lt=500, description="minutes")


load_predictor = lru_cache(Predictor)
load_retriever = lru_cache(lambda: Retriever(method="embedding"))


def predictor():
    with loading:  # a request that arrives during start-up waits instead of loading twice
        return load_predictor()


def retriever():
    with loading:
        return load_retriever()


def run(reading):
    if not MODEL_FILE.exists():
        raise HTTPException(503, "No model yet. Run: python -m copilot.train")
    return predictor().predict(reading.model_dump())


@app.get("/health")
def health():
    scores = json.loads(METRICS_FILE.read_text()) if METRICS_FILE.exists() else None
    return {"model_ready": MODEL_FILE.exists(),
            "test_scores": scores and {"dataset": scores["dataset"], **scores["test"]}}


@app.post("/predict")
def predict(reading: Reading):
    return run(reading)


@app.post("/diagnose")
def diagnose(reading: Reading):
    result = run(reading)
    if not result["failure_expected"]:
        report = "No failure expected."
        if result["tool_due"]:
            report += f" The tool is due for replacement: it has {result['tool_limit']} minutes of wear or more."
        return {"prediction": result, "report": report,
                "written_by": "template", "report_problem": None, "sources": []}
    queries, causes = build_queries(result), searchable(result)
    try:
        manuals = retriever()
    except ValueError as e:
        raise HTTPException(503, "No manuals yet. See docs/manuals.md") from e
    hits = manuals.search_many(queries, allowed=about_mills)
    excerpts = [manuals.excerpt(c, queries[found[0]]) for c, _, found in hits]
    written_by, problem = "llm" if llm_ready() else "template", None
    try:
        report = write_report(result, hits, excerpts)
    except (httpx.HTTPError, ReportError) as e:  # a failed report must not hide the failure warning
        logging.getLogger("uvicorn.error").warning("No LLM report: %s", e)
        report, written_by, problem = template(result, hits), "template", "The written report is not available."
    return {"prediction": result, "report": report, "written_by": written_by, "report_problem": problem,
            "sources": [{"id": i, "score": round(s, 3), "causes": [causes[n] for n in found if causes], **describe(c),
                         "excerpt": excerpts[i - 1]} for i, (c, s, found) in enumerate(hits, 1)]}


if DASHBOARD.exists():  # made by "npm run build"; last, so that it can't hide the API routes
    app.mount("/", StaticFiles(directory=DASHBOARD, html=True))
