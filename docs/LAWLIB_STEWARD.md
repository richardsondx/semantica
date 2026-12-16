# Steward record for the LawLib expansion

One implementation run against 9cc9fce. The requested M0–M3 plan is the charter.
The initial review branch was local. The follow-up authorizes publishing the
branch and merging through a PR once all checks pass. No recurring lease,
purchases, consumer pin changes or changes to the trusted kernel. Work is confined to
the optional Lean package, conformance fixtures, tests, CI and documentation.
No independent human approval or remote CI result is implied by local checks.

## M0 baseline

A fresh LawLib build completed 22 jobs in 5.0 seconds. The three existing suites
(test_axiom_gate_and_lawlib, test_deontic_temporal, test_extensions) passed
23 tests in 18.72 seconds. The legacy characterization checks the definitional
equality of Must and May. Preserve this for old clients.

Ranked gaps and bounds for this change

1. Deontic.lean collapses obligation and permission. Require a distinguishing
   model and an independent breach observation.
2. Defeasible.lean and Priority.lean use ordering and pairwise guards.
   Require explicit conflict and validate graphs before resolution.
3. Time.lean lacks history. Require deadline, repeal and late cure checks.
4. Consumer v1 records cannot support v2 replay. Test migration in isolation.
5. The existing umbrella lacks the other six general reasoning families.
   Require isolated imports and opt-in composition.
6. The old import test checks only age. Require theorem checks, invalid inputs,
   countermodels, fresh replay and tamper rejection across the new profiles.

Mechanical checks must pass with no admitted proofs. Report blocked consumer
evidence separately. Keep the original umbrella unchanged. No new dependencies.

## Decision log and local health checks

| Stage | Decision and evidence |
|---|---|
| M0 | Keep the default umbrella independent. Legacy.lean characterizes the old reduction. Test new modules in a separate route C consumer. The register contains 34 bindings, superseding the earlier nine-binding plan. |
| M1 | Preserve both deontic readings. Separate strict closure from default defeat and separate timely fulfillment from a later remedy. Test a day-30 filing against inclusive and exclusive deadlines. |
| M2 | Reuse the frame and selection operations. Use the Fin index of each structural equation to forbid cyclic inputs. Compare the closest-world and intervention answers on the same umbrella scenario. |
| M3 | Use exact common denominators so both Lean versions can build the modules. Exercise boundary mass and probability thresholds without a floating-point conversion. |

[Run the full local profile gate](../conformance/lawlib/check.py) with
`python conformance/lawlib/check.py`. The Python 3.11 CI job runs the same
command. The default build and the opt-in build are separate. The gate
checks the profile roster, compares executable results with a Python oracle,
rejects an intentionally false claim, checks transitive theorem axioms and
replays public bindings. The oracle and checker share no evaluation code.
The audit scans the named theorems in the current modules. The exact native
targets also pass Semantica's separate typed route C check.

Local evidence includes the two Lean builds (4.36.0 and 4.23.0), 38 theorem
closures and 58 passing tests in the original three suites plus
test_leanproof_routes, test_integrity_followup and test_binding.
The 58 tests took 70.49 seconds. This was a targeted regression run.
The new conformance gate covers the following finite domains.

| Profile | Compared cases | Bounds |
|---|---:|---|
| Deontic.KD | 64 | all two-world relations and events, origin 0 |
| Deontic.Best | 64 | binary ranks, conditions and outcomes on two worlds |
| Defeasible | 16 | two guards, two edge sets and both list orders |
| Temporal | 240 | stops 2 or 4, dates 0–4, absent or dated filing, both survival policies, two breach calculations |
| Modal | 80 | all two-world relations against five frame predicates |
| Epistemic | 128 | two worlds, one agent, all relations and events, both modes |
| Causal | 8 | both contexts and all unary Boolean equations |
| Counterfactual.Closest | 64 | same rank grid as Best, independent namespace |
| Counterfactual.Structural | 32 | causal grid with both assignments and predicted values |
| Spatial | 81 | both integer corners in a 3 by 3 grid, fixed outer rectangle |
| Probabilistic | 27 | two weights from 0–2 and thresholds 0, 1/2, 1 |

Total 804 comparisons. The generated matrix is printed only after successful
replay. These are regression counts, including invalid and empty models.
They are not counts of statutory claims. The fixture files also exercise
malformed, inapplicable and distinguishing cases outside the oracle grids.

## Migration boundary

The [per-binding rehearsal record](../conformance/lawlib/migration.json)
compares frozen Semantica 37958a6 and 9cc9fce on Lean Canadian Law 2d2bda4.
The test used an isolated git archive with only the Rules and Semantics
modules, set its default Lake target to CaLawSemantics, and materialized
the revision/language source paths from matching SHA-256 interpretation
spans. Those changes were confined to the test copy.

All 34 original bindings verified under v1. Under v2 all 34 returned
INSUFFICIENT for unresolved dependency IDs. Keep their original assumptions
and domains visible. Resolving those IDs alone may expose further restrictions.
Each binding requires review of its declared interpretation, dependencies
and encoded preconditions before a consumer pin change. No positive v2
migration verdict is claimed.

For the separate, narrower pilot, use a trusted local clone containing
the pinned consumer revision and Lean 4.23.0.

```sh
python conformance/lawlib/consumer.py /path/to/lean-canadian-law
```

The script reconstructs a clean temporary project and checks both original
language hashes. It binds a hypothetical report to the positivity of the
consumer's single-branch benefit calculation for whole dollars at zero
adjusted net income. It tests 2999, 3000, 3001, exact 27/100 and a capped
amount. The paired synthetic reporting clauses use inclusive day 30 in
English and strictly before day 31 in French. The pilot proves agreement
for every natural income and day. Changing the second cutoff to strictly
before day 30 produces a witness at income 3001 on day 30.
The fresh v2 proof and replay passed. This is a new, independent
formal claim. It does not certify eligibility, a duty in Canadian law, an
independent translation of either text, or the existing interpretation
dependencies.

## Follow-up review

The original default-rule pass recursed through every integer below the
queried atom. A three-rule chain ending at 1,000,000 now requires evaluating
only two lower default strata. The regression covers both rule orders and
a missing premise. The conformance runner also requires the published count
for each profile and checks that optimized Python cannot silently skip
proof, source or countermodel assertions. The theorem audit requires at
least the original 38 distinct names.

## Review boundary

No external spend or standing merge permission. Independent maintainer review,
the consumer migration and independent bilingual review pending. The
employment and authority examples are synthetic. The two pinned languages
share the consumer's declared arithmetic reading. A separately reviewed
EN/FR semantic comparison and any jurisdictional adoption require consumer
evidence. The nine family implementations are available for review without
changing that consumer or publishing a release.
