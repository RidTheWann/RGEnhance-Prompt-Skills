# Suite, results and report format

[grade.mjs](../scripts/grade.mjs) reads two JSON files, a suite and results, and prints a report. Unknown fields are rejected, so a typo fails loudly instead of being ignored. A leading byte order mark is accepted.

## Suite

```json
{
  "name": "support-replies",
  "description": "Optional note about what the suite covers.",
  "cases": [
    {
      "id": "refund-late",
      "input": "My order arrived 3 weeks late. Can I get a refund?",
      "split": "dev",
      "note": "Why this case exists.",
      "assert": [
        {"type": "contains", "value": "refund", "ignore_case": true},
        {"type": "max_words", "value": 120},
        {"type": "judge", "id": "empathy", "min": 4}
      ]
    }
  ]
}
```

- `id`: letters, digits, `.`, `_` or `-`, unique in the suite.
- `input`: any JSON value; the grader stores it for reference and does not read it.
- `split`: `dev` (default) or `holdout`.
- `assert`: at least one assertion. A run passes a case when every assertion passes.

## Assertions

| Type | Fields | Passes when the output |
|---|---|---|
| `contains` | `value`, `ignore_case` | includes the text |
| `not_contains` | `value`, `ignore_case` | does not include the text |
| `equals` | `value`, `ignore_case` | equals the text after trimming both |
| `starts_with` | `value`, `ignore_case` | starts with the text, ignoring leading whitespace |
| `ends_with` | `value`, `ignore_case` | ends with the text, ignoring trailing whitespace |
| `regex` | `pattern`, `flags` | matches the pattern; flags may use `i`, `m`, `s`, `u` |
| `not_regex` | `pattern`, `flags` | does not match the pattern |
| `max_chars`, `min_chars` | `value` | has at most or at least that many characters |
| `max_words` | `value` | has at most that many words |
| `max_lines` | `value` | has at most that many lines after trimming |
| `json` | none | parses as JSON after trimming, with no code fence around it |
| `json_path` | `path`, `value` | parses as JSON and has the path, such as `items[0].name`; equals `value` when given |
| `one_of` | `values`, `ignore_case` | equals one of the texts after trimming |
| `judge` | `id`, `min` | has a judgment with that id scoring at least `min` in the run |

A missing judgment fails its assertion, so an unjudged run never passes by accident.

## Results

```json
{
  "meta": {"model": "the model used", "date": "2026-12-20", "settings": "anything needed to repeat the run"},
  "runs": [
    {"case": "refund-late", "variant": "baseline", "output": "...", "judgments": {"empathy": 3}, "tokens": 412, "ms": 1830},
    {"case": "refund-late", "variant": "candidate", "output": "...", "judgments": {"empathy": 5}, "tokens": 388, "ms": 1710}
  ]
}
```

- `meta` is free-form and optional; record what someone needs to repeat the run.
- Each run names an existing case and a variant. Several runs of the same case and variant are repeats.
- `judgments`, `tokens` and `ms` are optional numbers.

## Report

```bash
node scripts/grade.mjs suite.json results.json [--baseline A --candidate B] [--fail-on-regression]
```

- `variants`: per variant, `runs`, `passed_runs`, `pass_rate`, `cases`, `cases_passed` (every run of the case passed), `tokens_mean` and `ms_mean` when recorded, and the same counts per split.
- `cases`: per case and variant, `runs`, `passed` and the distinct `failures` with the assertion `index`, `type` and `reason`.
- `flaky`: case and variant pairs that passed on some runs and failed on others.
- `comparison` (with `--baseline` and `--candidate`): for cases run by both, a case is a win when the candidate's pass fraction is higher, a loss when lower, a tie otherwise; `improvements` and `regressions` list the case ids; `sign_test_p` is the two-sided exact sign test over wins and losses.

Exit code 0 on success, 1 with `--fail-on-regression` when the comparison has regressions, and 2 for invalid files or options, with nothing printed to standard output.
