# Adversarial Results: Prompt 1 Campaign

This document records the Prompt 1 falsification campaign:
what ran, with which seeds and sizes, and what came out. The
defects found are recorded in
docs/FALSE_VERIFICATION_REGISTER.md with full detail. The
machine-readable record of the corpus run is
benchmark_adversarial/results.json, written by
benchmark_adversarial/run.py.

## Environment and commit

The campaign ran on branch steward/prompt1-false-verification,
based on main at 0b70dd0. The corpus and gate results below were
recorded at commit 8e307d5, the final code state of the
campaign.
The environment was Python 3.12.3 with z3-solver 5.5.0,
Hypothesis 6.173.2, and cvc5 installed, and Lean 4.36.0 through
elan with the repository exporter built. The cvc5 proof-pin
test that the Master Prompt entry had to skip ran in this
environment and passed.

## Corpus results

The corpus lives in tests/adversarial/. The benchmark runner
executed it in full at commit 8e307d5. Totals: 1305 cases,
1305 passed, 0 failed, 0 skipped. The runner's gate mode
exited 0.

Cases by class:

- Arithmetic: 18 cases, 18 passed.
- Backend agreement: 10 cases, 10 passed.
- Certificate integrity: 13 cases, 13 passed.
- Differential and metamorphic: 1200 cases, 1200 passed.
- Grounding regressions: 16 cases, 16 passed.
- Lean bridge: 20 cases, 20 passed.
- Logical structure: 10 cases, 10 passed.
- Semantic structure: 11 cases, 11 passed.
- Verification scope: 7 cases, 7 passed.

No case was skipped in this run. Every dependency the corpus
needs was present: z3, Hypothesis, cvc5, and the Lean
toolchain. In an environment missing one of them, the affected
cases skip with a stated reason, the CI step prints the
reasons, and the benchmark gate fails on any skip whose reason
is not a missing optional dependency.

## Differential campaign

Generator: random claim pairs over a fixed grammar.
Comparisons and arithmetic terms on two integer variables
(age 0 to 40, income 0 to 60) and one boolean (citizen),
combined with and, or, not, and modal wrappers in three forces.
Domain size: 5002 worlds.

Seeds and sizes: seed 20261212 produced 400 pairs. Each pair
runs two checks, one for the kernel verdict's internal
consistency and one comparing the SMT backend against the
kernel, so 800 cases. Seed 20261213 produced 200 metamorphic
cases. Each runs two checks, one for equivalent rewrites and
one for meaning-changing rewrites, so 400 cases. Total: 1200
cases.

First run, before the campaign fixes: 1109 passed, 91 failed.
Every failure was the same class. The SMT backend returned
REFUTED with no counterexample on pairs whose root force
differs, where the kernel returns the first admissible world.
The defect is register entry FV-26. After the fix, the full
campaign passed: 1200 of 1200.

The rules the campaign enforces: an SMT VERIFIED against a
kernel REFUTED fails the campaign. An SMT REFUTED against a
kernel VERIFIED fails the campaign. An SMT REFUTED must carry
a witness inside the declared values that truly distinguishes
the pair, or a force difference that explains it. An SMT
UNSUPPORTED is an allowed conservative outcome and is counted,
never treated as agreement.

The campaign's independence is cross-backend and metamorphic.
The kernel check and the test both read SIR semantics through
Expr.evaluate, so the campaign does not independently establish
SIR evaluation itself. That claim rests on the Lean kernel
model (guarantee register G2.4) and the hand-built cases in the
corpus modules, whose expected outcomes were worked out by
hand, from Lean's own evaluation, or from the audit record
before the code ran.

## Defects found

Six defects were found and fixed. Full records are in the
register, entries FV-21 to FV-26.

- FV-21: the SMT backend returned VERIFIED for a pair the
  kernel refutes on nested deontic force, and the large-domain
  certificate path issued that VERIFIED with a cvc5 proof pin.
  One false verification, at two levels. Fixed in 2f5a1ce.
- FV-22: the SMT backend returned REFUTED on a witness outside
  a sparse domain's declared values, where the kernel returns
  VERIFIED. Fixed in 2f5a1ce.
- FV-23: the SMT encoder crashed with KeyError on plain
  comparisons over rational variables. Fixed in 2f5a1ce.
- FV-24: check_ambiguity returned no finding for readings that
  differ only in nested force. Fixed in 2f5a1ce.
- FV-25: a domain variable with an empty values list crashed
  both backends with IndexError. Fixed in 2f5a1ce.
- FV-26: the SMT root-force path returned REFUTED with no
  witness, and outranked the consistency check. Found by the
  differential campaign on 91 of 400 pairs. Fixed in c78f9bd.

No defect found by this campaign remains unresolved. No fix
was architectural, so no item was handed to Prompt 2. The
register keeps two older open items: FV-20, a suspected
benchmark model error left unresolved by design, and FV-14, a
world-count accounting inconsistency that changes no verdict.

One fix in this campaign was itself wrong in its first form.
The first check_ambiguity fix compared canonical modal content
at the root as well as below it. The full suite then failed in
seven places: readings the certificate path wraps in the source
modality, stated as equivalent rewrites, drew AMBIGUOUS where
VERIFIED was correct. The comparison was narrowed to mirror
check_equivalence exactly, and the affected suites pass. The
episode is recorded in register entry FV-24. It is the reason
the corpus results above are recorded at the final code commit
and not at the commit where the fixes first landed.

## Historical reproduction

Phase 1 re-ran the historical record on this tree. The Nat
subtraction elector case (FV-01) refutes through both bridge
entry points with counterexample age 17, and the stored Fault
and Model replays pass; the case is in the corpus at
tests/adversarial/test_lean_bridge.py. The certificate tamper
battery re-tests the forgery classes of FV-02, FV-05, and
FV-11: every material change was rejected. The grounding
regressions module re-tests the partial readings of FV-04 and
FV-10: all 16 sources are refused by strict grounding. Twenty
historical incidents are catalogued in the register.

One reported anomaly did not reproduce. A probe against a
pre-merge tree reported a Lean let binding drawing REFUTED
with no counterexample. Run in-tree on this tree, the same
definition verifies, and the certificate carries the expected
candidate. The case is in the corpus so the shape stays
watched. The register records the examination.

## Test counts

Before the campaign, the suite collected 358 tests in the
with-dependencies environment. After the campaign, it collects
1663. The README count was updated to 1663, the measured
with-dependencies total. The corpus accounts for 1305 of the
new tests. The full suite at the final code commit passed in
the with-dependencies environment: 1663 passed, 0 failed, 0
skipped. In a pytest-only environment the same tree gives
1238 passed, 413 skipped with stated reasons, and 2 failed,
both failures being the documented SMTUnavailable pair that a
missing z3 causes. Full-suite results in both environments are
recorded in docs/RESEARCH_REGISTER.md, entry for Prompt 1.

## What zero failures here means

The campaign found no false verification in the corpus classes
after the fixes, across 1305 corpus cases and the generated
campaign. That is a statement about the cases run: the classes
covered, the grammar generated, the domains declared, and the
seeds used. It is evidence, and the register entry G1.2 rests
on it. It is not a proof that no future case can fail. A claim
outside the generated grammar, a domain shape the corpus does
not build, or a defect class nobody has demonstrated yet can
still exist. The guarantee register says this in its trust
assumptions, and this campaign leaves that sentence standing.
