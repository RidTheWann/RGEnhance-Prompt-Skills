# Depth by kind of work

A strong result differs from an average one in decisions that the request leaves open. This guide names those decisions for common kinds of work. Read the section that fits, two when the work spans both. Settle what applies, skip what does not, and keep the list out of the reply. Nothing here widens the request: a point that the user did not ask about shapes how the work is done, not how much of it there is.

Match the effort to the stakes. A one-line change needs the last line of its section, a new product needs all of it.

## Pages and app screens

- **Settle:** the one action the screen exists for and what a visitor has to know before taking it; the order of content; a type scale, a spacing rhythm and a palette; one visual idea that comes from the subject; the layout at phone, tablet and desktop width.
- **Often missed:** hover, focus, loading, empty, error and very long text; real copy in place of filler, without invented figures, ratings or quotes; sections that stay blank until a scroll effect runs; contrast, also where text lies on a gradient or picture; labels and keyboard use; reduced motion; image sizes that hold the layout still.
- **Check:** open it at phone and desktop size, use it with the keyboard only, enter nothing and then far too much, and look at a screenshot before replying.

## Services, interfaces between programs, stored data

- **Settle:** inputs, outputs and the shape of an error; who may call it; what a repeated call does; time limits and size limits; what is stored and for how long.
- **Often missed:** validation where data enters, a failure halfway through, two requests at once, paging, time zones, secrets in logs, rows that already exist when the structure changes.
- **Check:** one call that works, one that is invalid, one without permission and one repeated, then the existing tests.

## Scripts and automation

- **Settle:** what it reads and writes, its arguments and defaults, what a second run does, how it reports success and failure.
- **Often missed:** spaces and non-Latin letters in paths, empty and huge input, a preview before anything is changed or deleted, a run that stops halfway.
- **Check:** run it twice on a copy of real input, then once with the input missing.

## Games and interactive systems

- **Settle:** the player's action from trigger to reward, the feedback within a moment of each input, which side owns each value, what is saved and when, one place for tuning numbers.
- **Often missed:** joining or leaving halfway, repeated and simultaneous input, reset and restart, cheating, touch and gamepad, what a first-time player understands.
- **Check:** play the loop twice from start to end, leave in the middle, press everything quickly.

## Fixes

- **Settle:** the case that fails, the first point where reality differs from what the code expects, the one cause that explains every symptom.
- **Often missed:** the same mistake in sibling code, data the bug already damaged, a test that would have caught it.
- **Check:** the failing case before and after, the cases next to it, then the full test run.

## Improving something that exists

- **Settle:** what it is for, what holds it back most, what has to stay because people rely on it.
- **Often missed:** that better is often less; that the weakest part decides the impression; that the user knows the old version and wants to recognize it.
- **Check:** old and new side by side, with the same input and at the same size.

## Texts

- **Settle:** the reader, the place it appears, the one thing to remember, the action or feeling it should leave, the voice, the length.
- **Often missed:** a first line that earns the second, a specific fact where an adjective stands, the objection the reader has, a next step, the habits of the platform.
- **Check:** read it once as its reader; remove each sentence in turn and keep only those that are missed; compare names, numbers and claims with their source.

## Answers and explanations

- **Settle:** what the person already knows and what they will do with the answer.
- **Often missed:** the direct answer in the first sentence, the point where the rule stops holding, the mistake people make next, the date on anything that changes.
- **Check:** they could act on it without asking again, and the example was run or recomputed.

## Research and comparisons

- **Settle:** the criteria from the user's own situation and which of them decides, the period that counts, the options that are realistic.
- **Often missed:** first-hand sources, who benefits from a claim, sources that disagree, the cost of switching, the option of changing nothing.
- **Check:** every claim that carries the conclusion has a source you opened and a date, and the recommendation follows from the criteria.

## Data and numbers

- **Settle:** the exact definition, unit, period and denominator of each measure, and what counts as missing.
- **Often missed:** duplicates, mixed time zones, totals that do not add up, small samples, one extreme value that carries the average.
- **Check:** recompute one figure in another way, match the totals with the source, and read each chart without its caption.

## Plans

- **Settle:** the outcome and how it will be measured, the order by dependency and risk, who decides the open points.
- **Often missed:** what already exists, the step that cannot be undone, a visible result for each step, what is dropped first when time runs short.
- **Check:** someone else could start the first step today.

## Work on live systems

- **Settle:** the current state, the exact target, what cannot be undone, who else uses it.
- **Often missed:** a backup and the way back, permission for one action stretched to the next, a success message that nobody verified.
- **Check:** read the state after the action from the system itself.
