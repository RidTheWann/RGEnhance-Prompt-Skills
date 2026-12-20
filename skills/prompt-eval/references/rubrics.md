# Rubrics and judging

Use a model or a person as judge only for qualities that deterministic assertions cannot measure. A judge is another prompt, so it needs the same care: clear criteria, evidence, a fixed output format and a check that it agrees with people.

## Write the rubric

- One criterion per score, each tied to the outcome the prompt exists for: correct, complete, follows the requested format, appropriate tone, safe.
- Anchor every score with a description of what earns it. For a 1 to 5 scale, describe at least 1, 3 and 5 in concrete terms.
- Decide the pass threshold for each criterion before reading any output, and record it as a `judge` assertion with `min`.
- Keep criteria independent. A long answer should not score higher on correctness because it scored high on completeness.

## Judge prompt for single outputs

```text
Score the response against each criterion. Use only the request and the response below.

<request>
{{input}}
</request>
<response>
{{output}}
</response>
<criteria>
correct: 5 = every claim is accurate for the request; 3 = minor errors that do not change the outcome; 1 = a wrong answer or advice.
complete: 5 = covers every part of the request; 3 = one part thin or missing; 1 = most parts missing.
</criteria>

For each criterion, quote the passage that decides the score, then give the score.
Return JSON: {"correct": {"evidence": "...", "score": 1-5}, "complete": {"evidence": "...", "score": 1-5}}
```

## Judge prompt for pairwise comparison

```text
Two responses answer the same request. Compare them only on the criteria below.

<request>
{{input}}
</request>
<response id="1">
{{first}}
</response>
<response id="2">
{{second}}
</response>
<criteria>
{{criteria}}
</criteria>

For each criterion, quote what decides it in each response and say which response meets it better, or that they tie.
Length alone is not a reason to prefer a response.
Return JSON: {"criteria": [{"name": "...", "evidence": "...", "better": "1" | "2" | "tie"}], "overall": "1" | "2" | "tie"}
```

Map `1` and `2` back to variants only after judging. Randomize which variant appears first for each case, and record the order with the verdict.

## Control judge bias

- Position: judges tend to favor one position. Randomize order per case, and for important decisions run each pair in both orders; count a win only when both orders agree.
- Length: judges tend to favor longer answers. Say that length alone is not a merit, and add a length assertion where length matters.
- Self-preference: a judge can favor text in its own style. When possible, check a sample with a different judge or a person.
- Leakage: the judge sees only the request, the outputs and the criteria, never the variant names or the hypothesis.

## Calibrate before trusting

1. Label 5 to 10 outputs yourself, including clear passes, clear failures and close calls.
2. Run the judge on them and compare. Where it disagrees, sharpen the anchors or the evidence requirement and rerun.
3. Record the agreement rate in the evaluation report; a judge that agrees with you on fewer than about four in five labeled cases is not ready to decide a change.
