# Predictive Maintenance Copilot

Predicts machine failure from sensor readings, explains the cause with SHAP, and finds
the matching repair steps in equipment manuals with RAG.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "src"
```

## Run

```powershell
python -m copilot.data download      # AI4I 2020 dataset from UCI
python -m copilot.train              # compare 3 models, save the best
python -m copilot.tune               # tune with cross-validation, save the winner (about 4 min)
python -m copilot.eval_rag           # needs the manuals, see below: Recall@1, @3, @5
python -m pytest
uvicorn copilot.api:app --app-dir src --reload
```

Open http://127.0.0.1:8000/docs and try `/diagnose`.

If the download fails, get the CSV from https://archive.ics.uci.edu/dataset/601 and save it
as `data/raw/ai4i2020.csv`. To check the code without it, run `python -m copilot.data demo`
and `python -m copilot.train --demo`.

The manuals aren't in this repository. Get them from the links in [docs/manuals.md](docs/manuals.md)
and save them in `data/manuals/` under the file names given there.

**Demo scores are for testing only. Do not report them.**

## Model results (AI4I 2020)

5-fold cross-validation repeated 3 times on the 80% training part:

| Model | PR-AUC | F1 | Precision | Recall |
|---|---|---|---|---|
| Decision Tree, default | 0.829 | 0.831 | 0.928 | 0.758 |
| Decision Tree, tuned | 0.885 | 0.870 | 0.988 | 0.780 |
| Random Forest, default | 0.889 | 0.862 | 0.931 | 0.806 |
| **Random Forest, tuned** | **0.911** | **0.892** | 0.970 | **0.829** |
| XGBoost, default | 0.868 | 0.837 | 0.896 | 0.789 |
| XGBoost, tuned | 0.877 | 0.825 | 0.863 | 0.797 |

Tuned Random Forest on the 20% test set: PR-AUC 0.901, F1 0.889, precision 0.966, recall 0.824.

`copilot.train` and `copilot.tune` both write `models/model.joblib`, so the last one you run is
the model the API uses.

## Search results

50 questions, 558 pages from four public PDF files, TF-IDF keyword search:

| Recall@1 | Recall@3 | Recall@5 |
|---|---|---|
| 0.34 | 0.56 | 0.60 |

This is the baseline to beat in Phase 3. A question counts as found if any correct page appears.
The questions were drafted with AI help from the manual pages, before seeing any search results.

## Documents

- [PRD](docs/PRD.md): what the project does and for whom
- [Architecture](docs/architecture.md): how it works
- [Rules](docs/rules.md): how to change it safely
- [Phases](docs/phases.md): what is done and what is next
- [Design](docs/design.md): the planned dashboard
- [Memory](docs/memory.md): decisions, results and warnings
- [Manuals](docs/manuals.md): sources, terms and file names
- [Build plan](docs/BUILD_PLAN.md): the original plan and interview notes

Dataset: AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository.
