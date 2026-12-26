# Phases

This is the current status. [BUILD_PLAN.md](BUILD_PLAN.md) is the original plan, with interview
notes and resume lines.

| Phase | Status |
|---|---|
| 1. ML model | Nearly done: exploration notebook left |
| 2. Real manuals | **In progress** |
| 3. Better search | **Nearly done**: database left |
| 4. LLM reports | **Nearly done**: 30 reports to check by hand |
| 5. Dashboard | **Nearly done**: user test left |
| 6. Ship | Started: code and automatic tests are on GitHub |

## Phase 1: ML model

- [x] Download the real data
- [x] Train and compare three models
- [x] Tune with cross-validation on the training part only
- [x] Results table in the [README](../README.md)
- [ ] Notebook: class balance, distributions, correlations

**Done when:** the notebook runs from top to bottom.

## Phase 2: Real manuals

- [x] Shortlist 5 to 10 public manuals ([list](manuals.md))
- [ ] Finish checking the terms (only the textbook is left)
- [x] Add the Army and Energy Department manuals
- [ ] Add the two OSHA manuals and the textbook (save by hand)
- [x] Move `sample_guide.md` into the test files
- [x] Draft 50 questions with the correct pages
- [ ] Check the questions by hand
- [x] Measure Recall@1, @3 and @5 with TF-IDF: 0.34, 0.56, 0.60
- [ ] Measure again once all six manuals are in

**Done when:** the baseline table is in the README.

## Phase 3: Better search

Needs Phase 2, because without real questions there is nothing to compare.

- [ ] Store the vectors in PostgreSQL with pgvector
- [x] Add embeddings (0.88 Recall@5)
- [x] Write better search queries from the drivers, and check them on real diagnoses
- [x] Give heat failures fitting pages
- [x] Give low and high speed, torque and power different advice
- [ ] Review the page list by hand (`eval/diagnoses.json`)
- [x] Combine keyword and embedding results with RRF
- [x] Compare all three methods on the same 50 questions: embedding wins

**Done when:** one table shows all three. Keep the simplest method if hybrid doesn't win.

## Phase 4: LLM reports

- [x] Choose a provider and test the connection (Granite 4.1 3B in Ollama, on this computer)
- [x] Keep the warning and passages when the LLM fails or replies in an unexpected format
- [x] Check that every citation number exists in the sources
- [ ] Check 30 reports by hand, including problems the manuals don't cover

**Done when:** citation accuracy is in the README.

## Phase 5: Dashboard

- [x] Add `threshold` to the API response, for the risk bar
- [x] Serve the dashboard from the API, so both share one address
- [x] Build the page described in [design.md](design.md)
- [ ] Watch one person use it without help

**Done when:** that person gets a diagnosis unaided.

## Phase 6: Ship

- [x] Push the code to GitHub
- [ ] Dockerfile and Compose
- [x] GitHub Actions running the tests
- [ ] Rate limit
- [ ] Deploy, making sure the server has a trained model (it isn't in Git)
- [x] Screenshot in the README
- [ ] Demo link in the README

**Done when:** the demo link works on someone else's device.
