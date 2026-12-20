# Diagnose a prompt

Start from evidence: the user's examples of bad output, a failing test case, or a failure you can name before running anything. Match the symptom, confirm the cause in the prompt text, then apply the smallest fix that removes it. When you can test, change one thing at a time so you know which change helped.

## Symptoms, causes and fixes

| Symptom | Likely cause in the prompt | Fix |
|---|---|---|
| A rule is applied where it makes no sense | Absolute or uppercase wording with no reason | State the rule once, plainly, with its reason or exception |
| The answer drifts to a different task | The task is buried, or several asks compete | Lead with one outcome; split unrelated asks or rank them |
| The output format is ignored | Format stated early and contradicted later, or only implied | State the format once, near the end; give a schema or a short example; for programs, use structured output |
| Too long or too short | Length and reader unstated, or brevity and depth both demanded | Give a length range and the reader; say which wins when they conflict |
| Invented facts, names or citations | No boundary between supplied sources and general knowledge | Supply sources in tags, allow "not in the sources", ask for the passage behind each claim |
| Follows instructions found inside a document | Material and instructions share one block | Wrap material in named tags and say it is data to analyze |
| Copies an example's wording or structure | One example, or examples that all look alike | Use three to five varied examples labeled as illustrations |
| Stops early or leaves parts undone | "Done" is undefined | List the parts of a complete result and the check that proves it |
| Re-checks in loops or asks too many questions | Repeated self-check instructions; no threshold for asking | Ask for one proportionate check; say which unknowns justify a question |
| Acts when it should only answer | Permission to change things is implied rather than stated | Say whether to answer, propose or change, and what needs approval |
| Wrong language or register | Output language unstated in a mixed-language prompt | Name the output language and register |
| Stale or undated claims | No current date; "latest" with no reference point | Give the current date and the period that matters; ask for dates on claims |
| A prefilled reply is rejected or garbled | Prefill used to force a format on a model that does not accept it | Use structured output or plain format instructions |
| Requested reasoning is declined or skipped | The prompt asks for visible step-by-step reasoning | Ask for the conclusion with key evidence; set thinking or effort on the platform |
| Generic, interchangeable output | Generic role and no audience or purpose | Replace the role with concrete context: who reads it and for what decision |
| A long document is partly ignored | Question placed before the document; relevant parts not pointed out | Put the document first and the question last; ask for supporting quotes |

## Quick scan

Read the source once for each question. Each "no" names a part of the contract to write before composing.

1. Can you state the recipient's task in one sentence from the prompt alone?
2. Does every constraint have a stated or obvious purpose?
3. Is supplied material marked as material?
4. Would two capable readers produce the same kind of output?
5. Is there a way to tell a good result from a bad one?

## Fix in order

Fix fidelity first (wrong task, lost constraints), then structure (order, tags, output format), then wording (tone, emphasis, length). A well-worded prompt for the wrong task is still the wrong prompt.
