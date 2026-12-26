# Architecture

## Current system

```mermaid
flowchart LR
    A[React dashboard] --> B[FastAPI<br>api.py]
    B --> C[Build features<br>data.py]
    C --> D[Random Forest<br>predict.py]
    D --> E[SHAP drivers<br>predict.py]
    E --> F[One search per driver<br>report.py]
    F --> G[Embedding search<br>rag.py]
    M[Manuals<br>.md and .pdf] --> G
    G --> H[Template or LLM<br>report.py]
    H --> I[Report and sources]
```

If the probability is below the threshold, `/diagnose` stops after SHAP and returns
"No failure expected".

## Modules

| Module | Job |
|---|---|
| `config.py` | Paths and the random seed |
| `data.py` | Download data, clean names, build features |
| `train.py` | Quick comparison of three untuned models |
| `tune.py` | Cross-validated tuning; produces the reported model |
| `predict.py` | Probability, SHAP drivers, and whether each is low or high |
| `rag.py` | Split manuals into chunks and search them |
| `report.py` | Turn drivers into a query; write the report |
| `eval_rag.py` | Recall@1, @3 and @5 for three search methods |
| `eval_diagnosis.py` | Whether diagnoses cite pages about the right problem |
| `eval_reports.py` | 30 reports to check by hand, and their score |
| `manuals.py` | Titles and web links of the manuals, and which pages are about mills |
| `api.py` | HTTP endpoints, input checks, and the built dashboard |
| `dashboard/` | React page, built with Vite |

## Model

**Inputs:** type (L, M, H), air temperature, process temperature, rotational speed, torque and
tool wear.

**Added features**

| Feature | Formula |
|---|---|
| `temp_diff` | process temperature − air temperature |
| `power_w` | torque × rotational speed × 2π / 60 |
| `strain` | tool wear × torque |

`TWF`, `HDF`, `PWF`, `OSF` and `RNF` are never inputs, because they describe the failure itself.

**Training:** 20% of the rows are held out for testing. Tuning, model choice and the threshold
(about 0.453) use only the other 80%.

**Saved file:** `models/model.joblib` holds `name`, `model`, `threshold` and `dataset`. Both
`train.py` and `tune.py` write it, so the last one run wins.

## Search

- PDF pages are cut into 900-character chunks. Pieces under 200 characters are skipped.
- `BAAI/bge-small-en-v1.5` turns each chunk into 384 numbers. It runs locally through `fastembed`,
  which avoids a large PyTorch install. The first run downloads about 67 MB.
- Each SHAP driver gets its own search. The report takes the best page for each driver in turn.
- Vectors and PDF text are saved in `data/manuals/.cache/`.
- Vectors are compared in memory, which is fast enough for 1,727 chunks.

## API

| Endpoint | Returns |
|---|---|
| `GET /health` | `model_ready` and the model's test scores |
| `POST /predict` | Model name, probability, threshold, `failure_expected`, drivers, and `tool_due` with its `tool_limit` in minutes |
| `POST /diagnose` | The prediction, a report, who wrote it (`llm` or `template`), `report_problem` if the LLM failed, and its sources, each with the readings it was found for |
| `GET /` | The dashboard, if it has been built |

| Status | Meaning |
|---|---|
| 422 | Invalid reading |
| 503 | No trained model or no manuals yet |

## Settings

`LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` come from the environment or from a `.env` file in the
project folder. Without a URL and a model, the app uses the plain template. The key is optional,
because models on your own computer need none.

## LLM reports

`report.py` asks the LLM about one excerpt at a time: pick the sentence that helps with this problem,
and reword it as an instruction, or answer NONE. The code does the rest:

- It writes the risk, the readings and the citation numbers.
- It drops a quote that isn't in the excerpt, and extends half a sentence to the full one.
- It shows the manual's sentence if the instruction adds words or loses an "if" or a "not".
- It sends only the excerpts shown on the page. The full passages also hold advice that is risky here.
- It remembers answers, because the same excerpts come back often.

If the LLM fails, or none of its quotes can be found, the response still has the prediction and the
sources, with the template as the report. A failed report must never hide a failure warning, so this is
not an error status.

## Known limits

- The model and manuals are loaded once. Restart the API after changing either.
- The quote check proves that a sentence is in the manual, not that it helps with the problem.
- The small local model often gives advice from passages about other equipment (3 of 6 cases). The app only
  gives it milling machine and motor pages.
- About a third of the pages cited in diagnoses don't fit the failure.
- The model misses nearly all tool wear failures. A fixed rule (`TOOL_LIMIT` in `predict.py`) warns from 200
  minutes of wear instead. The limit fits this dataset, not real tools.
- The page waits for the LLM: about 13 seconds when the model has to load first, less after that.
- The first run needs the internet to download the embedding model.
- PDF chunks are cut by length, so a section can be split mid-sentence.
- There is no login or rate limit. Add a rate limit before a public demo with a paid LLM.
- `joblib` files can run code when loaded. Only load models you trained yourself.

## Planned system

```mermaid
flowchart LR
    U[React dashboard] --> B[FastAPI]
    B --> P[Model and SHAP]
    B --> S[Embedding search]
    S --> V[(PostgreSQL<br>pgvector)]
    B --> L[LLM]
```

| Change | Phase | Reason |
|---|---|---|
| Embeddings in pgvector | 3 | Match meaning, not just shared words |
| Docker Compose for API and database | 6 | Same setup everywhere |
