# Dashboard design

This is the plan for Phase 5. Nothing here is built yet.

## Goal

A technician enters six readings and knows the risk, the likely reasons and the next checks,
all on one page.

## Layout

```
+---------------------------------------------------------------+
| Predictive Maintenance Copilot          Demo: synthetic data  |
+----------------------+----------------------------------------+
| Readings             | Failure expected                 99%   |
| Type        [L v]    | [==============|=====================] |
| Air temp    [302] K  |            threshold                   |
| Process     [310] K  +----------------------------------------+
| Speed      [1300] rpm| What raised the risk                   |
| Torque       [65] Nm | Strain       ==============            |
| Tool wear   [230] min| Temp gap     ====                      |
|                      | Speed        ====                      |
| [Diagnose]           +----------------------------------------+
| Load risky example   | Report, with [1] [2] links             |
| Load safe example    | Sources: file, section                 |
+----------------------+----------------------------------------+
```

Below 768px, use one column: readings, result, reasons, report.

## Form

| Field | API accepts | Range in the data |
|---|---|---|
| Type | L, M, H | L, M, H |
| Air temperature | above 250, below 350 K | 295.3 to 304.5 |
| Process temperature | above 250, below 400 K | 305.7 to 313.8 |
| Rotational speed | above 0, below 5000 rpm | 1168 to 2886 |
| Torque | 0 to below 200 Nm | 3.8 to 76.6 |
| Tool wear | 0 to below 500 min | 0 to 253 |

- Show °C beside each Kelvin value.
- Block values the API rejects.
- Allow values outside the data range, but warn that the prediction is less reliable.

## Result

- Lead with the words "Failure expected" or "No failure expected", then the percentage.
- Mark the threshold on the bar. The API must return it first; see [phases.md](phases.md).
- For a low score, add: "The model misses some failures. Follow your normal checks."
- Title the chart "What raised the risk", not "Cause". The API returns only readings that
  raised the risk, up to three.
- Use plain names: `strain` is "Tool strain", `temp_diff` is "Temperature gap", `power_w` is
  "Spindle power".
- Clicking `[1]` in the report moves to source 1.

## States

| State | What the user sees |
|---|---|
| Empty | "Enter readings, or load an example." |
| Loading | Button disabled, "Checking..." |
| No failure | Result only, no report |
| Invalid input (422) | Message beside the field |
| No model (503) | "The model isn't ready yet." |
| LLM failed (502) | "The report couldn't be written. Try again." |
| No connection | "Can't reach the service." Keep the entered values |

## Style

| Use | Colour | Contrast on white |
|---|---|---|
| Text | `#1B2430` | 15.7 |
| Secondary text | `#55606E` | 6.4 |
| Buttons, links, chart bars | `#1F5FA8` | 6.4 |
| No failure | `#1E7145` | 6.0 |
| Failure | `#B3261E` | 6.5 |
| Input borders | `#7C8794` | 3.7 |
| Page background | `#F4F6F8` | n/a |

- System font: 16px body, 20px headings, 40px for the percentage.
- Spacing in steps of 8px.
- No decoration that doesn't carry information.

## Accessibility

- Never show risk by colour alone; always include the words.
- Every field has a visible label with its unit.
- Everything works by keyboard, with visible focus.
- Announce the result to screen readers when it arrives.
- Give the chart's values as text too.
