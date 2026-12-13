# When a finite check proves agreement for every input

Consider two proposed age rules. “At least 18” and “over 17” agree for every integer age. Change the second rule to “over 18” and age 18 separates them. Add the assumption that the person is not 18 and they agree again. Add contradictory assumptions and the checker reports inconsistency.

[Semantica.Boundary.checkAll](../lean/SemanticaKernel.lean) handles all three cases with the same algorithm. The theorem quantifies over every finite expression in its language. No list of benchmark patterns appears in the proof.

## Guarantee

For any two supported rules and supported assumptions, the Lean checker returns verified **if and only if** all three statements hold.

1. At least one assignment satisfies every assumption.
2. The two readings have the same outer force, such as permission or obligation.
3. The readings agree on every assignment satisfying the assumptions, across all integers and Boolean values.

A refutation supplies an admissible assignment where the answers or the outer forces differ. Unsupported syntax yields `none`. Integer inputs include negatives unless assumptions exclude them. For ages, add an explicit nonnegative constraint.

## Why it works

Collect the constants from both rules and all assumptions. For every constant k, test k−1, k and k+1. Include zero even when the list is empty. A fixed threshold cannot distinguish values within one gap between constants. Every integer has a representative in this sample that preserves every comparison. For each variable the grid also includes both Boolean values.

The proof uses induction to show that replacing each input with a representative preserves the outcome through any nesting of conjunction, disjunction, negation, exceptions and first-match branches. It applies equally to the assumptions. Consequently a disagreement anywhere has a representative in the finite grid, and so does any assignment that makes the assumptions consistent.

| Lean declaration | What it establishes |
|---|---|
| `verified_iff` | Exact finite-domain criterion for the existing Lean model |
| `Boundary.covered` | Every integer has a representative |
| `Boundary.stable` | Substituting representatives preserves a rule’s truth |
| `Boundary.representative` | One grid assignment preserves an entire collection of rules |
| `Boundary.checkAll_verified_iff` | Necessary and sufficient conditions over all worlds |
| `Boundary.checkAll_refuted_valid` | Every returned counterexample is genuine under the premises |

## Try it

From the repository root run `lean lean/SemanticaKernel.lean`. The file contains eight examples checked by definitional equality. To experiment, insert this example before `end Boundary` in a local copy.

```lean
example : checkAll (.cmp "age" .ge 65) (.cmp "age" .gt 64) [] =
    some .verified := by rfl
```

Change 64 to 65 and compilation of this assertion should fail. The final two `#print axioms` commands expose the proof dependencies.

## Boundaries of the guarantee

- The method checks explicit formal expressions. It assumes the premises and cannot establish legal meaning, completeness of sources or the correct choice of a precedent.
- Fixed comparisons support all six integer relations. The extended comparator `cmpT` is refused, even if a particular term could simplify to a constant. A moving deadline such as `filed ≤ served + grace` needs another method.
- A single outer mode per reading is allowed. Nested modalities and modal assumptions are refused. An exception suspends a condition. Use a priority branch to reverse the answer.
- The result is universal over this grammar. The implementation materializes a Cartesian product, which can consume exponential time and memory. The proof provides no performance bound suitable for deployment.
- The separate Python checker and its parser are outside this theorem. The numerical stress tests and the synthetic benchmark remain empirical evidence. This theorem does not retroactively certify their translations or verdicts.

## Merge note, 2026-12-13

This file was written when the kernel model used integer values.
The kernel model now uses exact rational values. It also
compares nested deontic force, and the outer force of a reading.
The boundary theorems state their integer scope directly: each
one quantifies over worlds whose values are integers. Inside
the eligible fragment the nested force condition adds nothing,
because eligible readings carry no nested modal tags. The
guarantee above stands as written: exactness holds for
threshold expressions over integer worlds, and everything
outside that fragment is refused.
