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
| `POST /predict` | Model name, probability, threshold, `failure_expected`, drivers |
| `POST /diagnose` | The prediction, a report, who wrote it (`llm` or `template`), and its sources, each with the readings it was found for |
| `GET /` | The dashboard, if it has been built |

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
- About half of the pages cited in diagnoses don't fit the failure.
- The first diagnosis takes about 8 seconds while the model loads, then about 0.3 seconds.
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
