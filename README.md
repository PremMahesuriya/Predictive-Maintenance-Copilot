# Predictive Maintenance Copilot

[![Tests](https://github.com/PremMahesuriya/Predictive-Maintenance-Copilot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/PremMahesuriya/Predictive-Maintenance-Copilot/actions/workflows/tests.yml)

Predicts machine failure from sensor readings, explains the cause with SHAP, and finds
the matching repair steps in equipment manuals with RAG.

![The dashboard showing a risky reading](docs/dashboard.jpg)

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
python -m copilot.eval_rag           # compare 3 search methods (needs the manuals, see below)
python -m copilot.eval_diagnosis     # do diagnoses cite the right pages?
python -m pytest
uvicorn copilot.api:app --app-dir src --reload
```

The API documentation is at http://127.0.0.1:8000/docs.

GitHub runs the Python and dashboard tests on every push to `main` and every pull request. They use
small made-up data, so they check the code, not the model scores below.

### Dashboard

Needs Node.js 22 or later. Build it once, start the API, and open http://127.0.0.1:8000:

```powershell
cd dashboard
npm install
npm run build
cd ..
```

If the API was already running, restart it. To work on the page itself, keep the API running and
use `npm run dev`. Run the dashboard's tests with `npm test`.

If the download fails, get the CSV from https://archive.ics.uci.edu/dataset/601 and save it
as `data/raw/ai4i2020.csv`. To check the code without it, run `python -m copilot.data demo`
and `python -m copilot.train --demo`.

The manuals aren't in this repository. Get them from the links in [docs/manuals.md](docs/manuals.md)
and save them in `data/manuals/` under the file names given there.

**Demo scores are for testing only. Do not report them.**

### Written reports (optional)

Without this, a diagnosis shows the matching manual passages. With a language model, it starts with a
short report that lists what to check. The setup below is free and runs on your own computer.

1. Install [Ollama](https://ollama.com/download) and run `ollama pull granite4.1:3b` (2.1 GB).
2. Copy `.env.example` to `.env`. No key is needed.
3. Restart the API.

The model sees one passage at a time and only picks the most useful sentence. The code writes the risk, the
readings and the citation numbers. It also checks that every quote is in the passage, and shows the manual's
own sentence if the model's wording adds or drops something. If the model fails, the warning and the
passages still appear.

Results for 30 reports with Granite 4.1 3B on a laptop with a 4 GB graphics card:

| Check | Result |
|---|---|
| Quotes found in the cited passage (checked by code) | 45 of 45 |
| Checks that tell the technician to do something (judged by an AI assistant, not yet by a person) | 28 of 45 |
| Says "not covered" when given passages about other equipment | 3 of 6 |

So the reports are faithful but basic: most checks repeat a manual sentence, and some are not useful advice.
Earlier versions gave the model more freedom. It invented causes, cited passages that didn't exist
and once suggested to "increase the power supply". A person still needs to review the 30 reports:
fill in the `supported` column of `eval/reports.csv`, then run `python -m copilot.eval_reports score`.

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

### Tool wear warning

The model rarely sees tool wear failures coming, so a low score doesn't mean the tool is fine. A separate
rule says "Replace the tool soon" from 200 minutes of wear. The limit comes from the training rows, where
all 36 tool wear failures happened at 203 minutes or later. On the 2,000 test rows:

| | Model alone | Model or tool warning |
|---|---|---|
| Tool wear failures covered | 1 of 10 | 9 of 10 |
| All failures covered | 56 of 68 | 65 of 68 |
| Rows without a failure that get a message | 2 | 151 |

The warning is not a failure prediction: most tools past the limit still work. The model's scores above
don't include it.

## Search results

50 questions over 558 pages from four public PDF files:

| Method | Recall@1 | Recall@3 | Recall@5 |
|---|---|---|---|
| Keyword (TF-IDF) | 0.36 | 0.58 | 0.62 |
| Hybrid (RRF) | 0.46 | 0.72 | 0.80 |
| **Embedding (bge-small-en-v1.5)** | **0.60** | **0.86** | **0.88** |

A question counts as found if any correct page appears. The questions were drafted with AI help
from the manual pages, before seeing any search results, and use everyday words on purpose. That
favours embeddings. A person has not checked them yet.

For diagnoses, 243 real training failures were checked against a list of fitting pages:

| | At least one fitting page | Share of cited pages that fit |
|---|---|---|
| Phase 2 | 0.32 | 0.11 |
| One embedding search per reason | 0.68 | 0.47 |
| Only pages about mills and their motors | 1.00 | 0.59 |
| Room temperature search pointed at the motor | 1.00 | 0.69 |
| Separate advice for low and high readings, one passage per reason | 1.00 | 0.66 |

Heat failures (78 of the 243) rose from 0 to 1.00, because the search no longer returns pages about
grinders, drills or cooling towers. The last change lowered the score slightly and was kept: before it, 35 failures with low torque
were told to reduce a cutting force that was already too low.

The page list was fixed before the test and left unchanged.
The searches were adjusted on these same failures, so expect lower scores on new ones. "Fitting"
means the page covers the problem, not that following it would have prevented the failure.

## Documents

- [PRD](docs/PRD.md): what the project does and for whom
- [Architecture](docs/architecture.md): how it works
- [Rules](docs/rules.md): how to change it safely
- [Phases](docs/phases.md): what is done and what is next
- [Design](docs/design.md): how the dashboard looks and behaves
- [Memory](docs/memory.md): decisions, results and warnings
- [Manuals](docs/manuals.md): sources, terms and file names
- [Build plan](docs/BUILD_PLAN.md): the original plan and interview notes

Dataset: AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository.
