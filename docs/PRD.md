# Product requirements

## Problem

When a machine shows unusual readings, a technician has to answer three questions: will it
fail, why, and what should I do? The readings, the model and the repair manual usually sit in
separate places, so the answers come slowly.

## Product

Predictive Maintenance Copilot takes one set of sensor readings and returns:

1. The probability of failure.
2. The readings that pushed the probability up.
3. The matching manual sections, in a report with numbered sources.

It is a portfolio project built on a synthetic dataset. It is not for use on real machines.

## Users

| User | Needs |
|---|---|
| Maintenance technician (main user) | A clear risk, a likely cause and the checks to do |
| Maintenance engineer | Evidence behind the result, and sources to verify |
| Recruiter or interviewer | A working demo and honest, repeatable results |

## Requirements

| ID | Requirement | Phase | Status |
|---|---|---|---|
| R1 | Predict failure from six readings | 1 | Done |
| R2 | Compare three models fairly and keep the best | 1 | Done |
| R3 | Show up to three readings that raised the risk | 1 | Done |
| R4 | Reject invalid readings with a clear error | 1 | Done |
| R5 | Search manuals and return numbered sources | 2 | Done. About two thirds of the cited pages fit the failure |
| R6 | Measure search quality on 50 questions | 2 | 50 drafted, to be checked by hand |
| R7 | Compare keyword, embedding and hybrid search | 3 | Done: embedding wins |
| R8 | Write the report with an LLM, citing sources | 4 | Done with a local model. Basic, mostly manual quotes |
| R9 | Say so when the manuals don't cover the problem | 4 | Partly: 3 of 6 test cases |
| R10 | Provide a web dashboard | 5 | Done, not yet tried by another person |
| R11 | Provide a public demo | 6 | Not started |
| R12 | Warn when the tool is due for replacement | 5 | Done, from 200 minutes of wear |

## Success measures

| Measure | Now | Target |
|---|---|---|
| Test F1 | 0.889 | Reached. Do not tune further against the test set |
| Test recall | 0.824 (56 of 68 failures) | Report as is |
| Recall@5 on 50 questions about real manuals | 0.88 | 0.80 or more (proposed) |
| Claims supported by the cited section, 30 reports | Not measured | 90% or more (proposed) |
| A new user gets a diagnosis without help | Not tested | Yes |

## Out of scope

- Live sensor streams, alerts and work orders
- Predicting when a failure will happen (the data has no time order)
- Controlling a machine
- User accounts, unless the public demo needs them

## Risks

| Risk | Response |
|---|---|
| The data is synthetic and its failures follow rules | Say so wherever results appear |
| About 1 in 6 test failures is missed | Never present a low score as proof that a machine is safe |
| Manual licences may forbid copying | Check terms first; keep restricted files out of Git |
| The LLM may invent repair steps | Restrict it to retrieved sections; check 30 reports by hand |
