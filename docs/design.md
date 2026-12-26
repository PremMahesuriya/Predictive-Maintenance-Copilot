# Dashboard design

Built in `dashboard/` with React and Vite.

## Goal

A technician enters six readings and knows the risk, the likely reasons and the next checks,
all on one page.

## Layout

```
+----------------------------------------------------------------+
| Predictive Maintenance Copilot   Demo on synthetic data  Ready |
+------------------+----------------------------+----------------+
| Readings         | Drawing of the machine     | Failure        |
| [Risky][Healthy] | with the current readings. | expected       |
| Grade [L][M][H]  | Parts linked to a          | 99.0%          |
| Air temp   [302] | predicted failure are red. | [=====|======] |
| ---|=====o--     |                            | Alarm level    |
| Process    [310] +----------------------------+----------------+
| ---|==o===--     | What raised the risk, and what the manuals  |
| Speed     [1300] | say                                         |
| Torque      [65] | Tool strain  =======   Passage, page link   |
| Tool wear  [230] | Temp gap     ==        Passage, page link   |
|                  +---------------------------------------------+
| [Diagnose]       | How far to trust this: test scores          |
+------------------+---------------------------------------------+
```

- Below 1180px, the result moves above the drawing.
- Below 760px, use one column: readings, result, drawing, reasons.
- Below 560px, hide the drawing's labels. They would be too small, and the form shows the values.

## Form

| Field | API accepts | Range in the data |
|---|---|---|
| Type | L, M, H | L, M, H |
| Air temperature | above 250, below 350 K | 295.3 to 304.5 |
| Process temperature | above 250, below 400 K | 305.7 to 313.8 |
| Rotational speed | above 0, below 5000 rpm | 1168 to 2886 |
| Torque | 0 to below 200 Nm | 3.8 to 76.6 |
| Tool wear | 0 to below 500 min | 0 to 253 |

- Start with typical values: the middle value of each reading in the data.
- Each reading has a box and a slider. The slider covers the range in the data, and its dark part
  covers the middle 90%.
- Show °C under each Kelvin label.
- Block values the API rejects.
- Allow values outside the data range, but warn that the prediction is less reliable.

## Result

- Lead with the words "Failure expected" or "No failure expected", then the percentage.
- Mark the threshold on the bar and label it "Alarm level".
- For a low score, add: "The model misses some failures. Follow your normal checks."
- Title the reasons "What raised the risk", not "Cause". The API returns only readings that
  raised the risk, up to three.
- Use plain names: `strain` is "Tool strain", `temp_diff` is "Temperature gap", `power_w` is
  "Spindle power".
- Say whether each reading is on the low or the high side, because the advice differs.
- If two reasons lead to the same page, show the passage once and link to it from the second.
- Put each manual passage beside the reason it was found for. Show the sentences that fit best;
  "Show more" opens the whole passage.
- With an LLM, show its report first, and say that an AI model picked the checks; selecting `[1]` moves to source 1.
- In the drawing, mark only parts linked to a reason, and only when a failure is expected.
  Tool strain marks the cutter and the chuck, because it combines wear and torque.
- Show the test scores on the page, including that the data is synthetic.
- Never show 0% or 100%. Use "under 0.1%" and "over 99.9%".
- If a reading changes after a result, say that the result is out of date.
- On a phone, scroll to the result when it arrives.

## States

| State | What the user sees |
|---|---|
| Before the first check | "Not checked yet" beside the drawing |
| Loading | Button disabled, "Checking..." |
| No failure | Green result, no reasons or passages |
| Tool past 200 min, no failure | Amber result, "Replace the tool soon", with the cutter in amber |
| Tool past 200 min and a failure | Red result, with one line about the tool |
| Readings changed | Result turns grey and asks for a new check |
| Invalid input (422) | Message beside the field |
| No model (503) | "The model isn't ready yet." |
| LLM failed | "The written report is not available." The result, reasons and passages stay |
| No connection | "Can't reach the service." Keep the entered values |

## Style

Colour follows control-room practice: grey while things are normal, amber for a worn tool, and red only for a fault or
an error.

| Use | Colours | Contrast |
|---|---|---|
| Secondary text on the page | `#526062` on `#E6E9E8` | 5.4 |
| Links | `#0F5C73` on `#E6E9E8` | 6.1 |
| Diagnose button | White on `#0F5C73` | 7.5 |
| Failure | White on `#C22A1C` | 5.8 |
| No failure | White on `#1D6A4B` | 6.5 |
| Labels on the drawing | `#B4C0BF` on `#1B2324` | 8.6 |
| Fault labels on the drawing | `#FF7A66` on `#1B2324` | 6.3 |
| Input borders | `#7B8888` on `#F6F7F6` | 3.4 |

- Barlow for text and Barlow Semi Condensed for headings and numbers. Both are bundled, so the page
  loads nothing from other sites.
- 16px body, 22px headings, 80px for the percentage.
- No decoration that doesn't carry information.

## Accessibility

- Never show risk by colour alone; always include the words.
- Every field has a visible label with its unit.
- Everything works by keyboard, with visible focus.
- Announce the result to screen readers when it arrives.
- Give the values behind the bars, sliders and drawing as text too.
- Stop the drawing's motion for people who ask for reduced motion.
