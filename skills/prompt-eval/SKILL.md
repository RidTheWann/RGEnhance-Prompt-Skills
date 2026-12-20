---
name: prompt-eval
description: "Use when the user wants evidence about a prompt rather than opinions: testing a prompt, system prompt, skill or agent instructions on real cases; comparing two versions (A/B); checking a change for regressions; writing assertions or a grading rubric; or deciding whether an edit actually helped. Builds a case suite, records runs, grades them with a script and reports wins, losses and regressions. For writing or rewriting the prompt itself, use prompt editing instead."
---

# Evaluate a prompt

Decide with evidence. A prompt change is an improvement only when it does better on cases that represent real use, without breaking cases that already worked, at a cost the user accepts.

## 1. Fix the question before looking at outputs

- Name the change under test and the variants, usually `baseline` (current) and `candidate` (new).
- State what "better" means as checks you can count: requirements met, valid format, correct facts, length in range, fewer needless refusals. Write them down before running anything, so the results cannot reshape the criteria.
- Hold everything else constant: model, settings, tools, input data and surrounding context.

## 2. Build the suite

- Collect 10 to 30 cases from real use where possible, then add edge cases, ambiguous requests, adversarial inputs and every language the prompt serves. A few cases that matter beat many near-duplicates.
- Mark about a quarter of the cases `holdout` and leave them out of every edit-and-retest cycle; they show whether an improvement generalizes or only fits the cases you tuned on.
- Give each case assertions. Prefer deterministic checks (text present or absent, regex, JSON fields, length) and add a `judge` score only for qualities a check cannot capture, such as helpfulness or tone.
- Write the suite in the format described in [suite format](references/suite-format.md).

## 3. Run each variant the same way

- Run every case once per variant in a fresh context, with the same model and settings. Repeat runs (three is a practical minimum) when outputs vary, because a single run can mislead.
- Record each output verbatim with its case and variant, plus token count and latency when available, in a results file.
- Keep the runs blind to the hypothesis: the model producing outputs sees only the prompt under test and the case input.

## 4. Judge what checks cannot

- Use a rubric with anchored scores and evidence requirements, as in [rubrics](references/rubrics.md).
- For pairwise judging, hide which variant produced which output, randomize the order, and record a verdict per case.
- Calibrate the judge on a handful of cases you labeled yourself before trusting it.

## 5. Grade and decide

Run the grader (Node 18 or later, no packages):

```bash
node scripts/grade.mjs suite.json results.json --baseline baseline --candidate candidate
```

The report gives each variant's pass rates by split, the cases that pass on some runs and fail on others (`flaky`), and a case-by-case comparison: wins, losses, ties, the cases that improved or regressed, and a two-sided sign test p-value. Add `--fail-on-regression` to make a script fail when any case regresses.

Read it in this order:

1. Regressions: open each one. A candidate that fixes ten cases and breaks one safety case can still be worse.
2. Holdout: gains on dev cases with flat or worse holdout results suggest the prompt was tuned to the suite.
3. Size: with few cases the sign test is a guide, not proof. A p-value under 0.05 from ten or more decisive cases is strong evidence; anything weaker is a direction to confirm with more cases.
4. Cost: compare `tokens_mean` and `ms_mean`; a small quality gain can be worth less than a large cost increase.

## 6. Report

Lead with the decision and the numbers behind it: number of cases, wins and losses, each regression with its cause, the holdout result, the cost change, and the model and settings used. State what was not tested. Keep the suite and results files so the next change is measured on the same cases.
