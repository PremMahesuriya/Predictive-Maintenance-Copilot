# Build plan

## Flow

```
Sensor reading -> features -> best ML model -> failure probability
                                  |
                                SHAP -> top drivers -> search query
                                                          |
                         manuals -> chunks -> retriever -> top sections
                                                          |
                                     LLM (or template) -> cited report
```

## Folders

| Path | Purpose |
|---|---|
| `src/copilot/data.py` | Download data, clean columns, build features |
| `src/copilot/train.py` | Compare Decision Tree, Random Forest, XGBoost |
| `src/copilot/predict.py` | Probability and SHAP drivers |
| `src/copilot/rag.py` | Chunk and search manuals (.md and .pdf) |
| `src/copilot/report.py` | Build the query, write the cited report |
| `src/copilot/api.py` | `/predict`, `/diagnose`, `/health` |
| `src/copilot/eval_rag.py` | Retrieval Recall@k |
| `data/manuals/` | Manuals used by RAG |
| `eval/questions.jsonl` | Questions with the correct section |

## Phases

### Phase 1: ML model (starter code included)
- Download the real data and train.
- Explore it in a notebook: class balance, distributions, correlations.
- Tune with cross-validation on the training part only.
- **Done when:** you have a table of PR-AUC, F1, precision and recall for all three models.

### Phase 2: Real manuals
- Remove `sample_guide.md`. Add 5 to 10 public manuals on milling machines, spindles,
  coolant and tool wear. Check that each one's terms allow your use, and don't push
  copyrighted PDFs to GitHub.
- Write 50 questions in `eval/questions.jsonl`. For PDFs, the section is `page N`.
- **Done when:** you have baseline Recall@1, @3 and @5 for TF-IDF.

### Phase 3: Better retrieval
- Add embeddings (sentence-transformers) stored in PostgreSQL with pgvector.
- Combine them with keyword search using RRF, as you did in ClipSearch.
- **Done when:** one table compares TF-IDF, embeddings and hybrid on the same 50 questions.

### Phase 4: LLM report
- Set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` as environment variables.
- Check 30 reports by hand: is every claim supported by the section it cites?
- Include cases the manuals don't cover. The report should say so.
- **Done when:** you have a citation accuracy figure.

### Phase 5: React dashboard
- A form for readings, a risk gauge, a SHAP bar chart, and the report with its sources.
- **Done when:** someone else can use it without your help.

### Phase 6: Ship
- Add a Dockerfile, Compose (API and PostgreSQL), GitHub Actions for tests, and a deployment.
- Put the result tables, a screenshot and a demo link in the README.

## Interview points

- **Why not accuracy?** Only about 3% of rows are failures, so always saying "no failure"
  scores about 97%.
- **Leakage:** `TWF`, `HDF`, `PWF`, `OSF` and `RNF` describe the failure, so they are not inputs.
- **Fair testing:** the model and threshold are picked on validation data. Test data is scored once.
- **Main limitation:** AI4I is synthetic, and its failures follow rules based on power,
  temperature difference and tool strain. Features like these make it easier than real
  factory data. Say this before they ask.
- **SHAP limits:** it shows what influenced the model, not proven physical causes.

## Resume lines (fill in only with your real results)

- Built a machine failure prediction system comparing Decision Tree, Random Forest and XGBoost,
  reaching [X] F1 and [X] recall on a held-out test set from 10,000 records.
- Developed a RAG assistant that writes cited repair guidance from equipment manuals, reaching
  [X] Recall@5 on [N] test questions.
