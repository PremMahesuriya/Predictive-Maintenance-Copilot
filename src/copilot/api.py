"""uvicorn copilot.api:app --app-dir src --reload   then open /docs"""
from functools import lru_cache
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .config import MODEL_FILE
from .predict import Predictor
from .rag import Retriever
from .report import build_queries, write_report

app = FastAPI(title="Predictive Maintenance Copilot")


class Reading(BaseModel):
    type: Literal["L", "M", "H"] = "L"
    air_temperature: float = Field(302.0, gt=250, lt=350, description="Kelvin")
    process_temperature: float = Field(310.0, gt=250, lt=400, description="Kelvin")
    rotational_speed: float = Field(1300, gt=0, lt=5000, description="rpm")
    torque: float = Field(60, ge=0, lt=200, description="Nm")
    tool_wear: float = Field(210, ge=0, lt=500, description="minutes")


@lru_cache
def predictor():
    return Predictor()


@lru_cache
def retriever():
    return Retriever(method="embedding")


def run(reading):
    if not MODEL_FILE.exists():
        raise HTTPException(503, "No model yet. Run: python -m copilot.train")
    return predictor().predict(reading.model_dump())


@app.get("/health")
def health():
    return {"model_ready": MODEL_FILE.exists()}


@app.post("/predict")
def predict(reading: Reading):
    return run(reading)


@app.post("/diagnose")
def diagnose(reading: Reading):
    result = run(reading)
    if not result["failure_expected"]:
        return {"prediction": result, "report": "No failure expected. No action needed.", "sources": []}
    try:
        hits = retriever().search_many(build_queries(result))
    except ValueError as e:
        raise HTTPException(503, "No manuals yet. See docs/manuals.md") from e
    try:
        report = write_report(result, hits)
    except httpx.HTTPError as e:
        raise HTTPException(502, "The LLM request failed") from e
    return {"prediction": result, "report": report,
            "sources": [{"id": i, "file": c.source, "section": c.section, "score": round(s, 3)}
                        for i, (c, s) in enumerate(hits, 1)]}
