from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from copilot import api, data, eval_rag, predict, rag, train, tune
from copilot.rag import Retriever

MANUALS = Path(__file__).parent / "fixtures" / "manuals"
RISKY = dict(type="L", air_temperature=302, process_temperature=310, rotational_speed=1300, torque=65, tool_wear=230)
SAFE = dict(type="M", air_temperature=300, process_temperature=310, rotational_speed=1540, torque=40, tool_wear=50)


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("run")
    with pytest.MonkeyPatch.context() as m:
        m.delenv("LLM_BASE_URL", raising=False)
        m.setattr(data, "DEMO_CSV", d / "demo.csv")
        m.setattr(train, "MODEL_FILE", d / "model.joblib")
        m.setattr(train, "METRICS_FILE", d / "metrics.json")
        m.setattr(api, "MODEL_FILE", d / "model.joblib")
        data.make_demo(1500)
        train.train(d / "demo.csv", "demo")
        p = predict.Predictor(d / "model.joblib")
        m.setattr(api, "predictor", lambda: p)
        manuals = Retriever(MANUALS)
        m.setattr(api, "retriever", lambda: manuals)
        yield TestClient(api.app)


def test_no_label_leakage():
    row = pd.DataFrame([{**SAFE, "machine_failure": 1, "twf": 1, "hdf": 1}])
    assert list(data.add_features(row).columns) == data.FEATURES
    assert not {"machine_failure", "twf", "hdf"} & set(data.FEATURES)


def test_uci_column_names():
    df = data.clean_columns(pd.DataFrame(columns=["Air temperature [K]", "Machine failure"]))
    assert list(df.columns) == ["air_temperature", "machine_failure"]


def test_risky_scores_higher_than_safe(client):
    risky, safe = (client.post("/predict", json=r).json() for r in (RISKY, SAFE))
    assert risky["probability"] > safe["probability"]


def test_diagnose_cites_sources(client):
    body = client.post("/diagnose", json=RISKY).json()
    assert body["prediction"]["failure_expected"] and body["sources"] and "[1]" in body["report"]


def test_missing_manuals_give_a_clear_error(client, tmp_path, monkeypatch):
    monkeypatch.setattr(api, "retriever", lambda: Retriever(tmp_path))
    r = client.post("/diagnose", json=RISKY)
    assert r.status_code == 503 and "manuals" in r.json()["detail"]


def test_bad_input_rejected(client):
    assert client.post("/predict", json={**SAFE, "type": "X"}).status_code == 422


def test_search_finds_cooling():
    assert "cooling" in Retriever(MANUALS).search("coolant flow and fan airflow")[0][0].section


@pytest.mark.parametrize("name", ["decision_tree", "random_forest", "xgboost"])
def test_shap_works_for_every_model(name, tmp_path, monkeypatch):
    import joblib
    monkeypatch.setattr(data, "DEMO_CSV", tmp_path / "d.csv")
    data.make_demo(800)
    x, y = data.load(tmp_path / "d.csv")
    model = train.candidates(y)[name].fit(x, y)
    joblib.dump({"name": name, "model": model, "threshold": 0.5, "dataset": "demo"}, tmp_path / "m.joblib")
    assert predict.Predictor(tmp_path / "m.joblib").predict(RISKY)["drivers"]


def test_tuned_model_can_be_used(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DEMO_CSV", tmp_path / "d.csv")
    monkeypatch.setattr(tune, "MODEL_FILE", tmp_path / "m.joblib")
    monkeypatch.setattr(tune, "METRICS_FILE", tmp_path / "metrics.json")
    monkeypatch.setattr(tune, "JOBS", 1)
    data.make_demo(800)
    tune.tune(tmp_path / "d.csv", "demo", dict.fromkeys(["decision_tree", "random_forest", "xgboost"], 1), repeats=1)
    assert predict.Predictor(tmp_path / "m.joblib").predict(RISKY)["probability"] > 0.5


def test_recall_accepts_any_correct_page():
    r = Retriever(MANUALS)
    top = r.search("coolant flow and fan airflow", 1)[0][0]
    right = {"source": top.source, "section": top.section}
    wrong = {"source": top.source, "section": "no such section"}
    ask = "coolant flow and fan airflow"
    questions = [{"question": ask, "answers": [wrong, right]}, {"question": ask, "answers": [wrong]}]
    assert eval_rag.recall_at(1, r, questions) == 0.5


def test_pdf_text_is_saved_until_the_file_changes(tmp_path, monkeypatch):
    reads = []
    monkeypatch.setattr(rag, "extract_pages", lambda path: reads.append(path) or [path.read_text()])
    pdf = tmp_path / "manual.pdf"
    pdf.write_text("old text")
    assert rag.pdf_pages(pdf) == rag.pdf_pages(pdf) == ["old text"] and len(reads) == 1
    pdf.write_text("much newer text")
    assert rag.pdf_pages(pdf) == ["much newer text"] and len(reads) == 2
