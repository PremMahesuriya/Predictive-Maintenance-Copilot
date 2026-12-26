# Project memory

Read this first when returning to the project. Update it when a decision or result changes.

Last updated: 2026-12-26

## Where things stand

- Phase 1 is nearly done. The exploration notebook is left.
- Phase 2 is under way: four PDF files from two US agencies are in, with 50 draft questions.
- Phase 3 is nearly done. PostgreSQL with pgvector is left; Docker Desktop must be running.
- Phase 5 is built. Someone else still needs to try the dashboard without help.
- Phase 4 runs with a free local model (Granite 4.1 3B in Ollama). The 30 reports still need a person's check.
- **Next:** pgvector, a stronger LLM, or check the questions by hand and add the last three [manuals](manuals.md).
- The full task list is in [phases.md](phases.md).

## Current model

Tuned Random Forest, trained on 80% of AI4I 2020 (10,000 rows, 339 failures).

| | PR-AUC | F1 | Precision | Recall |
|---|---|---|---|---|
| Cross-validation | 0.911 | 0.892 | 0.970 | 0.829 |
| Test | 0.901 | 0.889 | 0.966 | 0.824 |

On the test set it caught 56 of 68 failures, with 2 false alarms. To rebuild it, run
`python -m copilot.tune` (about 4 minutes on 12 threads).

## Search

50 questions, 1,727 chunks, Recall@5: keyword 0.62, hybrid 0.80, embedding 0.88. The API uses
embedding. The first keyword baseline was 0.60, before short fragments were removed.

Diagnoses: a fitting page in the top 3 for 68% of 243 training failures, up from 32%.

## Decisions

| Decision | Reason |
|---|---|
| Random Forest over XGBoost | Better cross-validated PR-AUC: 0.911 against 0.877 |
| Choose by PR-AUC | Failures are only 3.4% of rows |
| Keep `train.py` beside `tune.py` | Quick check against the full, slower run |
| Start with TF-IDF search | Free baseline to measure embeddings against |
| Embedding search, not hybrid | 0.88 against 0.80 Recall@5, and simpler |
| `fastembed` instead of `sentence-transformers` | Avoids a large PyTorch install |
| The API serves the built dashboard | One address, so no cross-site settings are needed |
| The dashboard centres on a drawing of the machine | The first version looked like a plain form; the drawing shows where the problem is |
| The API loads the model and manuals at start-up | The first diagnosis no longer waits for them |
| One search per SHAP driver | A single merged query returned vague pages |
| Speed, torque and power have separate low and high searches | Low torque was getting advice for high torque |
| Each reason gets one passage, with no fillers | The third slot was often filled with something unrelated |
| Diagnoses search only pages about mills and their motors | Heat failures were getting advice for grinders and drills |
| LLM is optional | The project runs without a key |
| A failed report is not an error | It must never hide the failure warning |
| Dataset and model stay out of Git | Both can be recreated with the README commands |
| GitHub Actions tests use made-up data | The dataset, model and manuals aren't in Git, so the real scores must be checked locally |

## Not proven yet

- A 3B model can't write a whole report safely: it invented causes and citations. Let it pick sentences only.
- Two whole-report requests timed out after 60 seconds. None has since the app sets `temperature` and
  `max_tokens` and sends one excerpt at a time.
- The 50 questions were drafted by an AI assistant from the manual pages. A person hasn't checked them.
- Results on real machines are unknown, because the data is synthetic.

## Watch out for

- The test set has been scored twice, before and after tuning. Neither score was used to
  choose a model. Don't tune against it.
- Running `train.py` replaces the tuned model.
- GitHub installs the newest allowed packages, so a test can fail there after a package update.
- A fixed rule warns from 200 minutes of tool wear, because the model flags none of the 34 plain tool wear
  failures in the training data. Don't move the limit to fit the test rows. It catches all 209 heat,
  power and overstrain ones. These numbers are from data it was trained on.
- Restart the API after retraining or changing manuals.
- The diagnosis searches were adjusted four times while looking at `eval/diagnoses.json`, so that
  score is optimistic. Don't change the page list to raise it.
- `MIDDLE` in `predict.py` holds medians of the training data. Update it if the dataset changes.
- `MILL_PAGES` in `manuals.py` lists page ranges by hand. A new manual is searched in full until its
  pages are added there.
- The Army manuals disagree with themselves on chatter: one page says lower the speed, another says
  raise it. Reports should show both sources.
- Changing the manuals changes Recall@k, so measure every method on the same set.
- Use Python 3.13; that is the version tested.

## Log

| Date | Change |
|---|---|
| 2026-12-22 | First training on real data; download crash on accented paths fixed |
| 2026-12-22 | Models tuned; test F1 rose from 0.831 to 0.889 |
| 2026-12-22 | Code pushed to GitHub |
| 2026-12-26 | Project documents added |
| 2026-12-26 | First real manuals and 50 questions added; search baseline measured |
| 2026-12-26 | Embedding and hybrid search added; diagnoses now search per driver |
| 2026-12-26 | React dashboard built, then redesigned |
| 2026-12-26 | Diagnoses limited to pages about mills; heat failures now get fitting pages |
| 2026-12-26 | Speed, torque and power advice now depends on whether the reading is low or high |
| 2026-12-26 | GitHub Actions added for both test suites |
| 2026-12-26 | LLM reports added with a local model, checked quotes and a review tool |
| 2026-12-26 | Tool wear warning added from 200 minutes; covers 9 of 10 test cases |
