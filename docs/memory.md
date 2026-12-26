# Project memory

Read this first when returning to the project. Update it when a decision or result changes.

Last updated: 2026-12-26

## Where things stand

- Phase 1 is nearly done. The exploration notebook is left.
- Phase 2 is under way: four PDF files from two US agencies are in, with 50 draft questions.
- **Next:** check the questions by hand and add the last three [manuals](manuals.md).
- The full task list is in [phases.md](phases.md).

## Current model

Tuned Random Forest, trained on 80% of AI4I 2020 (10,000 rows, 339 failures).

| | PR-AUC | F1 | Precision | Recall |
|---|---|---|---|---|
| Cross-validation | 0.911 | 0.892 | 0.970 | 0.829 |
| Test | 0.901 | 0.889 | 0.966 | 0.824 |

On the test set it caught 56 of 68 failures, with 2 false alarms. To rebuild it, run
`python -m copilot.tune` (about 4 minutes on 12 threads).

## Search baseline

TF-IDF, 50 questions, 1,933 chunks: Recall@1 0.34, Recall@3 0.56, Recall@5 0.60.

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
- The 50 questions were drafted by an AI assistant from the manual pages. A person hasn't checked them.
- Results on real machines are unknown, because the data is synthetic.

## Watch out for

- The test set has been scored twice, before and after tuning. Neither score was used to
  choose a model. Don't tune against it.
- Running `train.py` replaces the tuned model.
- Restart the API after retraining or changing manuals.
- Real diagnoses cite off-topic pages, such as cooling towers for a heat problem. Fix in Phase 3.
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
