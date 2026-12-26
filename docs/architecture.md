# Architecture

## Current system

```mermaid
flowchart LR
    A[Readings] --> B[FastAPI<br>api.py]
    B --> C[Build features<br>data.py]
    C --> D[Random Forest<br>predict.py]
    D --> E[SHAP drivers<br>predict.py]
    E --> F[Search query<br>report.py]
    F --> G[TF-IDF search<br>rag.py]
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
| `predict.py` | Probability and SHAP drivers |
| `rag.py` | Split manuals into chunks and search them |
| `report.py` | Turn drivers into a query; write the report |
| `eval_rag.py` | Recall@1, @3 and @5 |
| `api.py` | HTTP endpoints and input checks |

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

## API

| Endpoint | Returns |
|---|---|
| `GET /health` | `model_ready` |
| `POST /predict` | Model name, probability, `failure_expected`, drivers |
| `POST /diagnose` | The prediction, a report and its sources |

| Status | Meaning |
|---|---|
| 422 | Invalid reading |
| 502 | The LLM request failed |
| 503 | No trained model or no manuals yet |

## Settings

`LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` are environment variables. The app does not load a
`.env` file by itself. Without a URL and a model, it uses the plain template.

## Known limits

- The model and manuals are loaded once. Restart the API after changing either.
- An LLM reply in an unexpected format causes a 500 error instead of a 502.
- Nothing checks that the LLM's citations are correct.
- Diagnoses often cite off-topic pages. The query is a fixed list of words per driver, and the
  Energy Department guide also covers boilers, pumps and cooling towers.
- PDF text is saved in `data/manuals/.cache/`, so only the first load is slow.
- PDF chunks are cut by length, so a section can be split mid-sentence.
- There is no login or rate limit. Add a rate limit before a public demo with a paid LLM.
- `joblib` files can run code when loaded. Only load models you trained yourself.

## Planned system

```mermaid
flowchart LR
    U[React dashboard] --> B[FastAPI]
    B --> P[Model and SHAP]
    B --> S[Hybrid search]
    S --> K[Keyword search]
    S --> V[(PostgreSQL<br>pgvector)]
    B --> L[LLM]
```

| Change | Phase | Reason |
|---|---|---|
| Embeddings in pgvector | 3 | Match meaning, not just shared words |
| Merge both result lists with RRF | 3 | Needs ranks only, so the two score scales don't matter |
| React dashboard | 5 | Usable without API knowledge |
| Docker Compose for API and database | 6 | Same setup everywhere |
