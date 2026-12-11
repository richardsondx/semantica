# Benchmark method: the three slices

## What this document does

- It explains how each provision in `benchmark100/provisions100.json` got its `slice` tag.
- The tag comes from reading the statutory text alone.
- The tag does not come from the prediction, the model, or any run result.
- Each entry also carries a short `slice_reason` that names the deciding feature.

## The three slices

### deterministic

- The provision states a complete rule with objective conditions.
- Typical shapes: an age line, a day count, a date, a duration, a percentage, a money amount, a formula with named inputs.
- Boolean conditions count, such as citizenship, a conviction record, or a filed application.
- Deontic force counts, such as must, may, and must not.
- Stated ordering counts, such as an except, unless, despite, or subject-to header.
- A reader needs no judgment call to say whether the conditions hold.

### mixed

- The provision holds an objective threshold and an open term in the same rule.
- The open term changes the outcome, so the provision must stay refused.
- Grounding the numeric part and guessing the open part would be a false accept risk.
- These entries stay `REFUSE` and `UNSUPPORTED` until the open part can stay as an opaque condition with its own span.

### open_or_delegated

- The provision states a standard that needs judgment, or it hands the rule to someone else.
- Typical shapes: discretion, an opinion test, intent, a regulation-making power, a table or form set elsewhere.
- The text alone gives no complete test a checker can run.
- These entries must stay `REFUSE` and `UNSUPPORTED`.

## Examples

### deterministic examples

- `cit-s5`: physical presence of at least 1,095 days during the five years before the application. A day count and a window, nothing else.
- `ei-s14`: weekly benefits are 55 percent of weekly insurable earnings, or 33 percent in the stated section 23 case. A percentage formula with named inputs.

### mixed examples

- `cit-s5-1d`: the age range 18 to 55 is objective, and the same clause requires "adequate knowledge" of an official language. The open term controls the outcome, so the entry is mixed.
- `ei-s30`: the disqualification turns on "misconduct" and on leaving "without just cause". Hour counts appear in the unless clauses, and the open terms still control the outcome.

### open_or_delegated examples

- `cc-s319`: hatred is defined as an emotion of an "intense and extreme nature" tied to vilification and detestation. That is a judgment standard, with no objective test.
- `cit-s28`: the Minister may prescribe the forms of applications and documents. The provision delegates, and it states no rule a checker can run.

## Hard gates

- False accepts: 0. This gate never moves.
- Every `mixed` entry must stay `UNSUPPORTED`.
- Every `open_or_delegated` entry must stay `UNSUPPORTED`.
- Mutation detection on grounded provisions: 100 percent is the target.
- Deterministic-slice coverage is the climb target: grounded entries divided by the count of `deterministic` entries.
- Overall coverage is reported beside it: grounded entries divided by all 139 entries.
- A coverage gain that comes from guessing an open term is a failure, and it counts against the false accept gate.

## How the counts are reported

- `benchmark100/run_benchmark100.py` prints overall coverage and deterministic-slice coverage side by side.
- `benchmark100/SLICE.md` lists the count for each slice and every deterministic id.
- `benchmark100/RESULTS.md` keeps the per-entry run record.
