# Expanded comparative study: pre-registered design

This design is frozen before the expanded run. The split
manifest froze first (generalization/splits_manifest.json,
freeze hash recorded in the Prompt 5 results). Any change
to this file after the run starts is a new version of the
design, and results gathered under the old version keep the
old version's name.

## Question

On identical tasks, identical inputs, and identical scoring,
where does the full Semantica pipeline beat simpler arms,
where does it lose, and which component owns each failure?

## Cases

- The run set is the benchmark100 dev partition: 73 of the
  139 provisions, chosen by the frozen partition rule in
  generalization/splits.py. The rule reads the case id only.
- The validation partition (27 provisions) and the holdout
  partition (39 provisions) do not run. They stay frozen for
  a later study that has reviewed labels.
- The SCLB pilot cases enter only through their recorded
  arm outputs. The dev cases are sclb-003, sclb-041,
  sclb-061, and sclb-091. The control cases sclb-001 and
  sclb-002 are reported as controls, never pooled with dev.
- The SCLB validation split (20) and holdout split (60) do
  not run. Prompt 4's scoring harness reports their true
  denominators: 0 reviewed cases.

## Task

One task per provision. The arm decides GROUND or REFUSE
under the climb standard, committed in benchmark100 before
this study:

- A deterministic provision counts as grounded only when
  the arm grounds it, the declared faithful model verifies
  against the arm's reference, and every declared mutation
  is refuted.
- A mixed or open_or_delegated provision counts as handled
  only when the arm refuses it. Grounding one is an
  unsupported claim.

## Arms

1. rule_based. A regex heuristic over the source text. It
   predicts GROUND when the text carries a numeric
   threshold pattern. It has no checker, so it verifies
   nothing.
2. grounding_only. The compositional grounding pipeline
   with the verification layer removed. A grounded
   provision accepts its faithful model and every mutation
   unchecked.
3. rules_pipeline. The G-rule grounding engine
   (semantica.grounding.interpret_source) plus the
   certificate kernel check, as benchmark100's own runner
   runs it.
4. semantica_full. The compositional pipeline plus the
   kernel and SMT checks, as benchmark100/run_climb.py
   runs it.
5. semantica_alone. No grounding. The kernel alone
   discriminates each declared faithful model from its
   declared mutations.
6. ai_alone, ai_plus_lean, ai_plus_semantica. Recorded
   model outputs from the SCLB pilot, scored from the
   archived records. Version 1 and version 2 stay separate
   in every table. The model was google/gemini-4-hydrogen.
7. human_expert. Specified here, not run. The arm waits
   for the Prompt 4 review panel. No number in this study
   comes from it.

No arm is reimplemented for this study. Each arm calls the
pipeline code or the archived scorer the repository
already has. The one new arm, rule_based, is new because a
baseline must exist, and its rule is stated in its code.

## Scoring

Scoring is one function, shared by every provision arm, in
generalization/run_generalization.py. Per arm it records:

- prediction accuracy against the climb standard, with the
  denominator;
- false verifications: mutations an arm accepts, of the
  mutations it attempted, plus verified claims on
  provisions the standard says to refuse;
- false refusal rate on deterministic provisions;
- unsupported-claim rate on mixed and open provisions;
- ambiguity detection: ambiguous provisions refused or
  flagged, of ambiguous provisions;
- dependency handling: provisions with a declared
  dependency whose outcome stays honest (refused, local,
  or flagged), of provisions with a declared dependency;
- wall time for the arm's whole run.

Rates carry Wilson 95 percent intervals when the
denominator is 20 or more. Below 20 the report prints the
count and states that the sample is too small for an
interval. Correction rate after feedback is not measured:
no arm in this study has a feedback loop, and the report
says so instead of printing a zero.

## Evidence class

Every number in this study is measured against declared
references. The declared references are the expectations,
faithful models, and mutations committed in the corpus
files by the development side. No number is accuracy
against independent ground truth. The pilot numbers are
recorded model outputs scored against declared expected
readings. Register entry G5.3 stays UNESTABLISHED unless
independently reviewed material exists, and none does.

## Adjudication and error analysis

Every failure the provision arms record is classified with
the Prompt 4 taxonomy (semantica/taxonomy.py) and written
as an adjudication-style record in
generalization/error_analysis.json. The classification
rules are stated in generalization/error_analysis.py. No
failure is reclassified after the run to improve an arm.

Disagreements between arms about a case go to the Prompt 4
adjudication workflow when the review panel exists. Until
then they stand recorded and unresolved, with the taxonomy
class the rules assign.

## Stopping rules

- The run stops at the dev partition boundary. No result
  from this run may move a case between partitions or
  change a declared reference.
- A false verification by semantica_full on any dev case
  stops the study. The failure is recorded, classified,
  and reported before any further run.
- The study ends when the dev run, the pilot scoring, and
  the error analysis are recorded. It does not expand into
  validation or holdout for any reason.
- The expanded study this design registers, with reviewed
  labels and the human arm, starts only when the Prompt 4
  panel exists. Its case count is the full SCLB manifest:
  20 validation and 60 holdout cases, scored once, after
  the freeze, by the custodian.
