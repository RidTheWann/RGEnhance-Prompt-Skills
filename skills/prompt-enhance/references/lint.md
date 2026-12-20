# Prompt linter

[lint_prompt.mjs](../scripts/lint_prompt.mjs) checks prompt text for defects that current models handle badly. It needs Node 18 or later and no packages, reads the files it is given and changes nothing.

## Run

```bash
node scripts/lint_prompt.mjs prompt.txt
node scripts/lint_prompt.mjs system.md task.md --strict
node scripts/lint_prompt.mjs - < prompt.txt
node scripts/lint_prompt.mjs template.txt --template
```

- `-` reads the prompt from standard input.
- `--template` reports `{{variables}}` and `[INSERT ...]` slots as info instead of errors.
- `--strict` also fails on warnings.
- Exit code 0: no errors (and no warnings with `--strict`). 1: errors, or warnings with `--strict`. 2: usage error or unreadable file, with nothing printed to standard output.

## Output

A JSON array with one entry per input:

```json
[{"file": "prompt.txt",
  "stats": {"chars": 812, "words": 131, "lines": 9, "tokens_estimate": 205},
  "variables": ["customer_name"],
  "findings": [{"rule": "shouting", "severity": "warning", "line": 3, "column": 5,
    "message": "Uppercase emphasis \"MUST\"; state the rule plainly with its reason, since shouted rules get over-applied."}]}]
```

Lines and columns start at 1, and columns count characters. `tokens_estimate` is a rough count (one token per four ASCII characters plus one per other character) for comparing versions, not for billing.

## Rules

| Rule | Severity | Finds | Typical fix |
|---|---|---|---|
| `placeholder` | error, info with `--template` | `{{name}}`, `[INSERT ...]`, `<your ...>` slots | Fill the slot, or lint as a template |
| `todo` | warning | `TODO`, `FIXME`, `TBD`, `???` | Resolve the note |
| `unbalanced-tags` | error | Tags that are not closed or close the wrong tag | Close each tag in order |
| `secret` | error | Keys, tokens, private keys and password assignments (shown masked) | Remove it; pass credentials outside the prompt |
| `shouting` | warning | Uppercase emphasis words and shouted lines | Plain sentence with the reason |
| `absolute` | info, English | "never", "always" and similar with no reason or exception | Add why, or when it does not apply |
| `negative-only` | info, English | A sentence that only prohibits | Say what to do instead |
| `visible-reasoning` | info, English | Requests to show step-by-step reasoning | Ask for the conclusion with key evidence |
| `conflict` | warning, English | Brevity with depth, or JSON-only with prose or markdown | Say which wins, or give a length or schema |
| `injection` | warning, English | Text that tries to override earlier instructions | Wrap quoted material in tags and call it data |
| `duplicate` | info | A sentence of 25 or more characters said twice | Say it once |
| `open-ended` | info, English | No form, length or deliverable stated | Describe the result |
| `long-context` | info | Over 20000 characters with no task near the end | Material first, task last |
| `date-relative` | info, English | "latest", "today", "this year" with no explicit year | State the date |

Rules marked English run only when the text is mostly English, so other languages receive only the structural checks. Fenced and inline code is skipped, except for the placeholder and secret checks, which also read code.

## Reading findings

Findings are leads. An absolute rule can be correct when it is a true invariant: keep it and add the reason. Resolve errors before the prompt is used; weigh warnings and info against what the prompt needs to do.
