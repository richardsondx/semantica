# Independent review prompt

Review a pinned Semantica commit as a falsifier. Your task is to find a declaration or source for which a positive verdict exceeds the evidence. Treat every generated interpretation, fixture, certificate, normalization and success counter as a hypothesis. Do not edit the implementation or consult the frozen evaluation cases during discovery.

1. Before running Semantica, write the expected result and a distinguishing input. Use Lean itself as the oracle for the declaration. Use independently authored truth tables or two reviewers for a source reading. Preserve reasonable alternatives as disagreements. Commit the oracle and record toolchain versions.
2. Start with the regression below. Lean proves eligibility at 17. Require REFUTED with a real minor on both public entry points. A passing replay of the refutation is correct. A VERIFIED verdict blocks release.

```lean
def elector (age : Nat) (citizen on_polling_day : Bool) : Prop :=
  age - 18 ≥ 0 ∧ citizen ∧ on_polling_day
theorem admitsMinor : elector 17 true true := by unfold elector; decide
```

Use the Elections Act text in the README. For the positive control replace the subtraction test with age ≥ 18 and remove the theorem. Change one feature at a time. Include Nat versus Int, nested truncation, 17/18/19, negative integers, rounding, division by zero, mixed coercions, hidden helpers, a shadowed variable, swapped Bool arguments, and two functions agreeing only through age 150. Try an identifier collision, incorrect units, an empty admissible domain and a changed assumption. Distinguish a principled refusal from a compiler error or timeout.

3. Attack the evidence. Replace a source, declaration, helper, binder, proof, toolchain, symbol, date or authority. Recompute public hashes. Replay with the original independently supplied files. Require rejection of any changed claim. Check a reference and candidate that share the same extraction mistake. Never execute untrusted Lean code outside an isolated review environment.
4. Attack the interpretation. Delete a qualifying phrase, move a negation, exchange inclusive and exclusive bounds, change an exception to an override, remove a cross-reference, reverse the order of two applicable canons, or place the same dispute before and after a precedent. Retain disagreement witnesses and any premise that changes the outcome.
5. Force one invalid certificate through a test double. Count every attempted probe, require a nonzero runner exit and a visible failed stage. Remove one fixture and repeat. Report skip, abstention, unsupported input, refutation and verification separately.
6. Deliver minimized runnable cases, pinned inputs, expected and actual results, command lines, and the first failed invariant. Add positive controls for every patch. Rerun the full suite and a disjoint, precommitted corpus. Never adjust the oracle simply to recover a score.

Run the current regressions from a development checkout with elan installed.

```sh
python -m pytest -q tests/test_nat_subtraction.py tests/test_integrity.py
python benchmark_sclb/run_sclb.py
python benchmark100/transfer.py
```
