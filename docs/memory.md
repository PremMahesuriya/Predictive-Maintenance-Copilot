# Project memory

Read this first when returning to the project. Update it when a decision or result changes.

Last updated: 2026-12-26

## Where things stand

- Phase 1 is nearly done. The exploration notebook is left.
- **Next:** Phase 2, a shortlist of real manuals with their terms checked.
- The full task list is in [phases.md](phases.md).

## Current model

Tuned Random Forest, trained on 80% of AI4I 2020 (10,000 rows, 339 failures).

| | PR-AUC | F1 | Precision | Recall |
|---|---|---|---|---|
| Cross-validation | 0.911 | 0.892 | 0.970 | 0.829 |
| Test | 0.901 | 0.889 | 0.966 | 0.824 |

On the test set it caught 56 of 68 failures, with 2 false alarms. To rebuild it, run
`python -m copilot.tune` (about 4 minutes on 12 threads).

## Decisions

| Decision | Reason |
|---|---|
| Random Forest over XGBoost | Better cross-validated PR-AUC: 0.911 against 0.877 |
| Choose by PR-AUC | Failures are only 3.4% of rows |
| Keep `train.py` beside `tune.py` | Quick check against the full, slower run |
| Start with TF-IDF search | Free baseline to measure embeddings against |
| LLM is optional | The project runs without a key |
| Dataset and model stay out of Git | Both can be recreated with the README commands |

## Not proven yet

- The LLM call has never been run.
- Recall@5 is 1.00, but on 6 questions and 6 placeholder sections. Don't report it.
- Results on real machines are unknown, because the data is synthetic.

## Watch out for

- The test set has been scored twice, before and after tuning. Neither score was used to
  choose a model. Don't tune against it.
- Running `train.py` replaces the tuned model.
- Restart the API after retraining or changing manuals.
- `sample_guide.md` is used by the tests, so update them when it is removed.
- Use Python 3.13; that is the version tested.

## Log

| Date | Change |
|---|---|
| 2026-12-22 | First training on real data; download crash on accented paths fixed |
| 2026-12-22 | Models tuned; test F1 rose from 0.831 to 0.889 |
| 2026-12-22 | Code pushed to GitHub |
| 2026-12-26 | Project documents added |
