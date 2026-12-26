import re
from pathlib import Path

import httpx
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from copilot import api, data, eval_rag, eval_reports, predict, rag, report, train, tune
from copilot.manuals import describe
from copilot.rag import Retriever
from copilot.report import DEFAULT_SEARCH, build_queries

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
        m.setattr(api, "METRICS_FILE", d / "metrics.json")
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
    assert 0 < body["prediction"]["threshold"] < 1 and body["written_by"] == "template"
    first = body["sources"][0]
    assert first["excerpt"] and set(first["causes"]) <= set(data.FEATURES) and first["causes"]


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


class FakeEmbedder:
    """Knows one idea, cooling, and counts how often it embeds the manuals."""
    name, calls = "fake", 0

    def vector(self, text):
        cool = any(w in text.lower() for w in ("coolant", "airflow", "chilly"))
        return np.array([1.0, 0.0] if cool else [0.0, 1.0])

    def passages(self, texts):
        self.calls += 1
        return np.array([self.vector(t) for t in texts])

    query = vector


def test_embedding_and_hybrid_find_what_keywords_miss(tmp_path):
    (tmp_path / "a.md").write_text("## Wear\nReplace the tool.\n\n## Heat\nCheck coolant level.\n")
    fake = FakeEmbedder()
    assert Retriever(tmp_path).search("chilly") == []
    for method in ("embedding", "hybrid"):
        assert Retriever(tmp_path, method, fake).search("chilly", 1)[0][0].section == "Heat"
    assert fake.calls == 1  # the second search reused the saved vectors
    (tmp_path / "a.md").write_text("## Heat\nCheck airflow.\n")
    Retriever(tmp_path, "embedding", fake)
    assert fake.calls == 2


def test_every_query_gets_a_page():
    found = Retriever(MANUALS).search_many(["coolant flow fan airflow", "sensor cable connector"])
    assert [(c.section, n) for c, _, n in found] == [("Heat dissipation and cooling", [0]), ("Sensor checks", [1])]


def test_queries_follow_the_drivers():
    ask = lambda *names: build_queries({"drivers": [{"feature": n, "side": predict.side(n, 0)} for n in names]})
    assert "coolant" in ask("temp_diff", "type")[0] and len(ask("temp_diff", "type")) == 1
    assert ask("type") == [DEFAULT_SEARCH]
    assert all(ask(f) != [DEFAULT_SEARCH] for f in data.FEATURES if f != "type")


def test_low_and_high_readings_get_different_searches():
    ask = lambda feature, value: build_queries({"drivers": [{"feature": feature, "side": predict.side(feature, value)}]})
    for feature, low, high in (("torque", 10, 65), ("rotational_speed", 1300, 2500), ("power_w", 3000, 9500)):
        assert ask(feature, low) != ask(feature, high)
    assert "reduce feed" in ask("torque", 65)[0] and "reduce feed" not in ask("torque", 10)[0]


def test_short_pdf_leftovers_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(rag, "pdf_pages", lambda path: ["MILLING CUTTERS.", "x" * 1000])
    assert [c.section for c in rag.read_pdf(tmp_path / "m.pdf")] == ["page 2", "page 2"]


def test_known_manuals_link_to_the_page():
    known = describe(rag.Chunk("doe_om_ch9.pdf", "page 117", "text"))
    assert known["url"].endswith("OM_9.pdf#page=117") and "Energy" in known["title"]
    assert describe(rag.Chunk("mine.md", "Heat", "text"))["url"] is None


def test_excerpt_skips_half_sentences_and_fits_the_query():
    text = "iven below. Store cutters in oil paper for years. Check the coolant level every day. Keep the floor clean and dry. Then the"
    chunk = rag.Chunk("m", "page 1", text)
    assert Retriever(MANUALS).excerpt(chunk, "coolant level", 1) == "Check the coolant level every day."


def test_health_reports_test_scores(client):
    body = client.get("/health").json()
    assert body["model_ready"] and 0 <= body["test_scores"]["recall"] <= 1


def test_diagnosis_uses_only_pages_about_mills():
    from copilot.manuals import about_mills
    assert about_mills(rag.Chunk("army_machine_tools.pdf", "page 200", ""))
    assert not about_mills(rag.Chunk("army_machine_tools.pdf", "page 88", ""))  # grinding machines
    assert about_mills(rag.Chunk("my_own_notes.md", "Coolant", ""))


def test_search_can_leave_out_sections():
    r, query = Retriever(MANUALS), "coolant flow fan airflow sensor cable"
    best = r.search_many([query])[0][0].section
    found = [c.section for c, *_ in r.search_many([query], allowed=lambda c: c.section != best)]
    assert found and best not in found


def test_excerpt_reads_checklists_and_skips_captions():
    r = Retriever(MANUALS)
    checks = rag.Chunk("m", "page 1", "Use the list below. Check mountings and secure them all X Keep the coolant clean at all times X Check bearings for wear X Done")
    assert r.excerpt(checks, "coolant", 1) == "Keep the coolant clean at all times."
    figure = rag.Chunk("m", "page 1", "Half a. FIGURE 3 SHOWS THE COOLANT PUMP. (3) Direct the coolant at the cutter teeth. The end")
    assert r.excerpt(figure, "coolant", 1) == "Direct the coolant at the cutter teeth."


def test_reasons_can_share_a_passage():
    found = Retriever(MANUALS).search_many(["coolant flow", "sensor cable connector", "coolant flow and fan airflow"])
    assert [n for *_, n in found] == [[0, 2], [1]]


def quote_all(content):
    """A reply that quotes the whole passage it was given."""
    passage = " ".join(content.split("Passage:")[1].split())
    return f"Quote: {passage}\nCheck: {passage}"


@pytest.fixture
def llm(monkeypatch):
    """A stand-in LLM. Set llm.reply to a text, a body (dict), an error or a function of the message."""
    class Fake:
        reply, sent = staticmethod(quote_all), []

    fake = Fake()
    fake.sent = []

    def post(url, json, **kwargs):
        fake.sent.append({"url": url, "json": json, **kwargs})
        reply = fake.reply(json["messages"][1]["content"]) if callable(fake.reply) else fake.reply
        if isinstance(reply, Exception):
            raise reply
        body = {"choices": [{"message": {"content": reply}}]} if isinstance(reply, str) else reply
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    report.ask_llm.cache_clear()
    monkeypatch.setenv("LLM_BASE_URL", "http://llm.test/v1/")
    monkeypatch.setenv("LLM_MODEL", "stand-in")
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    monkeypatch.setattr(report.httpx, "post", post)
    yield fake
    report.ask_llm.cache_clear()


def test_llm_report_cites_real_passages(client, llm):
    body = client.post("/diagnose", json=RISKY).json()
    assert body["written_by"] == "llm" and body["report_problem"] is None
    assert body["report"].startswith("Risk: a failure is expected")
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", body["report"])}
    assert cited and cited <= {s["id"] for s in body["sources"]}
    assert llm.sent[0]["url"] == "http://llm.test/v1/chat/completions"


def test_the_llm_sees_only_what_the_page_shows(client, llm):
    sources = client.post("/diagnose", json=RISKY).json()["sources"]
    sent = [s["json"]["messages"][1]["content"].split("Passage:\n")[1] for s in llm.sent]
    assert sent == [s["excerpt"] for s in sources]


def test_the_same_question_is_asked_once(client, llm):
    client.post("/diagnose", json=RISKY)
    first = len(llm.sent)
    client.post("/diagnose", json=RISKY)
    assert len(llm.sent) == first


def test_the_key_is_sent_only_if_there_is_one(client, llm, monkeypatch):
    client.post("/diagnose", json=RISKY)
    assert llm.sent[-1]["headers"] == {"Authorization": "Bearer not-a-real-key"}
    report.ask_llm.cache_clear()
    monkeypatch.setenv("LLM_API_KEY", "")
    client.post("/diagnose", json=RISKY)
    assert llm.sent[-1]["headers"] == {}


@pytest.mark.parametrize("wear, due", [(199, False), (200, True), (230, True)])
def test_a_worn_tool_gets_its_own_warning(client, wear, due):
    body = client.post("/diagnose", json={**SAFE, "tool_wear": wear}).json()
    assert body["prediction"]["tool_due"] is due and body["prediction"]["tool_limit"] == 200
    if not body["prediction"]["failure_expected"]:
        assert ("due for replacement" in body["report"]) is due


def test_no_failure_makes_no_llm_call(client, llm):
    assert client.post("/diagnose", json=SAFE).json()["written_by"] == "template" and not llm.sent


@pytest.mark.parametrize("reply", [
    httpx.ConnectError("offline"), {"error": "bad key"}, {"choices": []}, {"choices": [{"message": {"content": None}}]},
    "", "Check the belt.", "Quote: Replace the drive belt today.\nCheck: Replace the belt.",
])
def test_a_failed_report_keeps_the_warning(client, llm, reply):
    llm.reply = reply
    r = client.post("/diagnose", json=RISKY)
    body = r.json()
    assert r.status_code == 200 and body["prediction"]["failure_expected"] and body["sources"]
    assert body["written_by"] == "template" and body["report_problem"] and "belt" not in body["report"]


def test_the_report_says_when_nothing_is_covered(client, llm):
    llm.reply = "NONE"
    body = client.post("/diagnose", json=RISKY).json()
    assert body["written_by"] == "llm" and report.NOT_COVERED in body["report"]


PASSAGE = "Mills are strong. If vibration occurs, the speed should be reduced. Never run a dull cutter."


@pytest.mark.parametrize("quote, check, shown", [
    ("If vibration occurs, the speed should be reduced.", "If vibration occurs, reduce the speed.",
     "If vibration occurs, reduce the speed."),
    # Each of these changes the meaning, so the manual's own sentence is shown
    ("the speed should be reduced", "Reduce the speed.", "says: \"If vibration occurs, the speed should be reduced.\""),
    ("the speed should be reduced", "If vibration occurs, reduce the power supply.", "says: \"If vibration"),
    ("the speed should be reduced", "If vibration occurs, reduce the speed by 50.", "says: \"If vibration"),
    ("the speed should be reduced", "If", "says: \"If vibration"),
    ("Never run a dull cutter.", "Run a dull cutter.", "says: \"Never run"),
])
def test_only_the_manuals_words_reach_the_report(quote, check, shown):
    advice = report.find_advice(f"Quote: {quote}\nCheck: {check}", PASSAGE)
    assert advice == shown if not shown.startswith("says") else shown in advice


def test_report_review_sheet():
    row = {"covered": "yes", "claims": "4", "supported": "3", "says_not_covered": "no"}
    swapped = {"covered": "no", "claims": "0", "supported": "", "says_not_covered": "yes"}
    result = eval_reports.score([row, {**row, "supported": ""}, swapped])
    assert result["supported"] == 0.75 and result["reports checked"] == 1
    assert result["said so when not covered"] == "1 of 1"
