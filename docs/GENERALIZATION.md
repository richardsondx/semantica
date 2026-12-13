# Generalization and comparative effectiveness

Prompt 5 of the programme asked where Semantica
generalizes, where it fails, which component owns each
failure, and whether it beats simpler alternatives on
identical tasks. This page states what the study measured
and what it did not. The full generated report is
generalization/RESULTS.md. The design froze before the
run, in generalization/STUDY_DESIGN.md.

## The study

- The split manifest froze first: generalization/
  splits_manifest.json, built by generalization/splits.py.
  A hash rule over case ids partitions the 139
  benchmark100 provisions into 73 dev, 27 validation, and
  39 holdout. The rule reads the id only.
- Only the dev partition ran. Validation and holdout stay
  frozen. The SCLB validation and holdout splits did not
  run either: 0 of 20 and 0 of 60 cases carry reviewed
  labels, and Prompt 4's harness reports every metric on
  them as not measurable.
- One task, one scoring function, five provision arms.
  A deterministic provision counts as handled only by a
  verified claim. A mixed or open provision counts as
  handled only by a refusal.
- Every number is measured against declared references:
  the expectations, faithful models, and mutations
  committed in the corpus files. No number is accuracy
  against independent ground truth.

## Results on the dev partition

- semantica_full handled 47 of 73 cases under the
  standard. It accepted 0 of 72 mutations attempted. It
  made 0 verified claims on provisions the standard says
  to refuse. It refused or left unverified 13 of 38
  deterministic provisions, and it grounded 13 of 35
  mixed and open provisions without a verified claim.
  The climb report treats opaque-only grounding of a
  mixed provision as a separate, weaker outcome. The
  pre-registered standard counts it as an unsupported
  claim, and this study keeps that count.
- grounding_only handled 22 of 73. It accepted 105 of
  105 mutations unchecked. Removing the verification
  layer removes the false-verification protection with
  it. That is the ablation contrast, and it is the
  strongest comparative result in this study.
- rules_pipeline handled 35 of 73. It refused every
  mixed and open provision and verified no deterministic
  provision in the dev partition. The G-rule engine's
  coverage is narrow, and its refusals are clean.
- rule_based handled 26 of 73. The regex baseline
  claimed 9 of 35 mixed and open provisions on a pattern
  match. It verifies nothing.
- semantica_alone handled 66 of 73, the highest count.
  Read it with its task in view: the kernel alone
  discriminated declared faithful models from their
  declared mutations, refuting 96 of 108. It accepted 12
  mutations the full pipeline's grounding would never
  have produced. It reads no source text, so its claims
  say nothing about whether a declared model matches its
  provision. Its score measures discrimination on
  declared material. It does not measure grounding.

## The dependency scope finding

- Eight dev provisions carry an unresolved dependency
  under the climb record's scope guard. semantica_full
  issued verified claims on all eight. semantica_alone
  issued verified claims on seven of the eight.
- The corpus-level climb report names the flagged ids.
  The per-case verdict carries no scope limit. A reader
  of one verdict cannot see that the result is local.
  The error analysis records each case as a dependency
  gap against the arm's verdict scope. Closing it needs
  a scope field on the verdict, and no prompt has built
  one yet.

## Addendum, 2026-12-13: the scope field is built

- The climb pipeline now records the scope on each
  grounded verdict. A provision whose text trips the
  scope guard records scope local-condition and names
  the unresolved dependency on the record. A provision
  with no such dependency records scope whole-provision.
  The full pipeline arm carries the scope on its study
  record, and the dependency honesty measure counts a
  verified claim as honest when the record states the
  local-condition scope and names the dependency.
- The study reran on the fixed pipeline on 2026-12-13.
  Dependency honesty for semantica_full is now 8 of 8.
  The Prompt 5 run recorded 0 of 8. Both numbers stand
  in the record: the first measures the pipeline before
  the fix, the second after it.
- Every other semantica_full measure reproduced the
  Prompt 5 run exactly: accuracy 47 of 73, false
  verifications 0 of 72 mutations. No verdict changed.
  The fix qualifies the claim on the eight records and
  changes nothing the pipeline decides.
- semantica_alone still counts 1 of 8 on this measure.
  That arm reads no source text, so no scope discipline
  can attach to its records. Its claims run over
  declared models only, as its own section above
  states.
- One observation from the rerun: the semantica_alone
  mutation count for cpp-s10 varies between runs. Its
  domain holds 65,536 worlds, so the SMT backend
  decides, and the accepted count came out at 1, 2, and
  3 of 3 across repeated runs, on the base tree and on
  the fixed tree alike. The arm total therefore reads
  11 of 108 in this rerun against 12 of 108 in the
  Prompt 5 run. The variance predates the fix and sits
  in the SMT path, outside the scope change.

## The recorded pilot

- The SCLB pilot arms enter through archived records.
  Version 1 is the as-run record. Version 2 is the
  archived re-score. The two never pool.
- Version 1, dev cases sclb-003 and sclb-091: AI alone
  1 of 2, AI plus Lean 0 of 2, AI plus Semantica 0 of 2.
- Version 2 re-score, dev cases sclb-003, sclb-041,
  sclb-061, and sclb-091: each arm 3 of 4 correct, with
  2 abstentions each. AI plus Lean recorded 1 false
  verification. AI alone and AI plus Semantica recorded
  0.
- The pilot has six cases in total. It supports no
  superiority claim for any arm. Its denominators are
  too small for intervals, and the report says so at
  each line.

## Failures

- The run and the re-score produced 187 failure records,
  each classified with the Prompt 4 taxonomy in
  generalization/error_analysis.json. Grounding errors
  are 165 of 187: the grounding layer's coverage is the
  binding constraint on every arm that reads source
  text. Dependency gaps are 17, interpretation disputes
  2, source ambiguity 2, and translation errors 1.
- Every record stands unresolved. No adjudicator exists
  yet. The Prompt 4 workflow takes them up when the
  panel exists.

## What this study does not establish

- Accuracy on unseen legislation. The benchmark100
  corpus is a development corpus, and the phrase maps
  were developed on it before this partition existed.
  A frozen split of a development corpus is still a
  development corpus. Register entry G5.3 stays
  UNESTABLISHED.
- Any claim about the validation or holdout partitions.
  They did not run.
- Any comparison with human experts. The human arm is
  specified in the study design and waits for the
  Prompt 4 panel.
- Correction rate after feedback. No arm here has a
  feedback loop, and the study reports the metric as
  not measured.
