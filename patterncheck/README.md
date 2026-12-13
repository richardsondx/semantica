# Can Semantica handle patterns outside the original 50?

The unchanged checker accepted 16 equivalent rewrites and refuted 16 faulty ones. All 16 witnesses distinguished the answers. The number-matching baseline got 13 of 32 right. No abstentions or false verifications occurred. These are 16 deliberately chosen synthetic rules, each tested twice. They are not 32 independent draws from real life.

## What made these rules different?

In every original SSVB first reading, each input reduced to one yes/no test. For example, once you know whether an applicant is at least 18, changing their age from 19 to 20 makes no difference. We checked the sealed reference tables. Varying one input produced at most two distinct answer patterns over the other inputs.

Now consider a filing that must happen by the end of a grace period. For a fixed grace period of two days, a notice served on day 1, 2 or 3 moves the last filing day to 3, 4 or 5 respectively. There are already three different cutoffs. One yes/no flag for the service day cannot represent all three.

Every new reference has at least four distinct answer patterns along some input. Each differs from the other 15 even after permitting variable renaming. That establishes a concrete difference from the original first readings on these grids. The same logic can be encoded differently using more predicates. The operators themselves existed in Semantica before this experiment.

## What the checks establish

- The [cases](cases.tsv), [protocol](PROTOCOL.md), Python evaluator and scorer were committed at b72e0fd before the first prediction. The author designed the cases and tests together. No separate custodian or blind evaluation was used here.
- Semantica evaluated inputs from 0 to 6. Across 15,190 combinations, each reference and both proposals matched a separate exact arithmetic evaluator. [All verdicts, witnesses and error counts](first.json) are recorded.
- In a follow-up, Z3 4.15.4 found no counterexample to any intended equivalence over nonnegative integers and found a disagreement for every faulty pair. This checks the mathematical labels under the supplied translations. Semantica’s verdicts remain bounded by its input grids.
- Domain choices matter. The window-overlap test permits inverted windows. The shortcut it rejects is correct if both starts must precede or equal their own ends. The other tests likewise concern explicit mathematical conditions, not the validity of the underlying facts.

## Replay

Run from the project root with the development dependencies installed.

```sh
python -m patterncheck.run
python -m patterncheck.symbolic
```

The first command checks the committed results and the new rules' structural controls. The second checks the labels with Z3. To reproduce the comparison against all original sealed tables locally, run `python -m patterncheck.referee ../semantica-review/ssvb/sealed`. The original evidence remains local under its study protocol.
