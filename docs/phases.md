# Phases

This is the current status. [BUILD_PLAN.md](BUILD_PLAN.md) is the original plan, with interview
notes and resume lines.

| Phase | Status |
|---|---|
| 1. ML model | Nearly done: exploration notebook left |
| 2. Real manuals | **Next** |
| 3. Better search | Not started |
| 4. LLM reports | Not started (basic code exists) |
| 5. Dashboard | Not started |
| 6. Ship | Not started (code is on GitHub) |

## Phase 1: ML model

- [x] Download the real data
- [x] Train and compare three models
- [x] Tune with cross-validation on the training part only
- [x] Results table in the [README](../README.md)
- [ ] Notebook: class balance, distributions, correlations

**Done when:** the notebook runs from top to bottom.

## Phase 2: Real manuals

- [ ] Shortlist 5 to 10 public manuals on milling, spindles, coolant and tool wear
- [ ] Check and record the terms of each one
- [ ] Remove `sample_guide.md` and update the tests that use it
- [ ] Write 50 questions with the correct file and section
- [ ] Measure Recall@1, @3 and @5 with TF-IDF

**Done when:** the baseline table is in the README.

## Phase 3: Better search

Needs Phase 2, because without real questions there is nothing to compare.

- [ ] Run PostgreSQL with pgvector
- [ ] Add embeddings
- [ ] Combine keyword and embedding results with RRF
- [ ] Compare all three methods on the same 50 questions

**Done when:** one table shows all three. Keep the simplest method if hybrid doesn't win.

## Phase 4: LLM reports

- [ ] Choose a provider and test the connection
- [ ] Return a 502 when the reply has an unexpected format
- [ ] Check that every citation number exists in the sources
- [ ] Check 30 reports by hand, including problems the manuals don't cover

**Done when:** citation accuracy is in the README.

## Phase 5: Dashboard

- [ ] Add `threshold` to the API response, for the risk bar
- [ ] Let the dashboard's address call the API
- [ ] Build the page described in [design.md](design.md)
- [ ] Watch one person use it without help

**Done when:** that person gets a diagnosis unaided.

## Phase 6: Ship

- [x] Push the code to GitHub
- [ ] Dockerfile and Compose
- [ ] GitHub Actions running the tests
- [ ] Rate limit
- [ ] Deploy, making sure the server has a trained model (it isn't in Git)
- [ ] Demo link and screenshot in the README

**Done when:** the demo link works on someone else's device.
