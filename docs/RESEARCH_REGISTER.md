# Research register

This register records each programme step in order. Each entry states
what was checked, what was observed, and what remains open. Entries are
appended. Entries are never rewritten to improve a result.

## Entry 1, 2026-12-12: Master Prompt opening, inspection and reproduction

Scope: commit f5065ddb8199f2e3713e6c7d0bbec742d58ad72e, branch
verification-integrity, one commit on top of main at 7f2e804. The work
ran on a Linux machine with Python 3.12.3, Lean 4.36.0 through elan,
pytest 9.1.1, z3-solver 5.5.0 and Hypothesis 6.173.2 where stated.
No code was changed during this entry. Every result below comes from a
command run on this machine.

### Inspection

The full tree was read before any reproduction run: README.md, docs/
(VERIFICATION.md, ADVERSARIAL_REVIEW.md, GUARANTEES.md, SCOPE.md,
RESEARCH.md, BENCHMARK_METHOD.md, criticisms/REGISTER.md),
semantica/, lean/, tools/, tests/, benchmark/, benchmark100/,
benchmark_sclb/, the CI workflows, and examples/lean-condition.

Facts established by inspection:

- docs/GUARANTEES.md already exists. It states six design properties
  and 15 invariants. It says plainly that these properties are argued
  from the construction of the kernel and guarded by tests. It does
  not claim machine-checked proofs about the kernel itself.
- The kernel verdict vocabulary in semantica/ is VERIFIED, REFUTED,
  AMBIGUOUS, INCONSISTENT, INSUFFICIENT and UNSUPPORTED. The kernel
  has no separate abstention verdict and no separate implementation
  failure verdict. Abstention is recorded in the benchmark arm
  scoring and in benchmark_sclb/pilot_metrics.py.
- The strengthened Lean bridge in tools/lean_bridge.py supports
  trusted standalone Lean modules. It declines sibling project
  imports. docs/VERIFICATION.md states this limit.
- lean/LawLib in this tree holds its modules at the top level, for
  example lean/LawLib/Bilingual.lean and lean/LawLib/Priority.lean.
  The package layout at lean/LawLib/LawLib/ exists only on the
  parallel PR #1 branch, steward/lawlib-contributor-architecture at
  242ee38. That branch is a sibling of this tree. It is not an
  ancestor of f5065dd. Guarantees that depend on the package layout
  are recorded as unresolved dependencies in docs/guarantees.json.

### Reproduction results

Claim 1: the full test suite passes, 335 tests.

- With z3-solver and Hypothesis installed: 335 collected, 334 passed,
  1 skipped, 0 failed. The skipped test is tests/test_round3.py
  line 184. It needs cvc5. cvc5 is absent on this machine.
- Without z3-solver and Hypothesis, with elan on PATH: 317 passed,
  5 skipped, 3 failed. Two failures raise SMTUnavailable because
  z3-solver is absent: tests/test_enums.py and one test in
  tests/test_integrity.py. The third failure is
  tests/test_readme_sync.py. It collected 323 tests in that
  environment and compared them with the README count of 335.
- Without elan on PATH, the Lean bridge tests also fail. The error
  is a missing lake executable. That is an environment fault. The
  same tests pass with elan on PATH.
- Finding: the collected total of 335 is exact. The phrase 335
  passed is exact only on a machine that also has cvc5. On this
  machine the exact result is 334 passed and 1 skipped.

Claim 2: the Nat subtraction false verification is fixed.

- Fresh run of the bridge on examples/lean-condition/Fault.lean:
  verdict REFUTED. Counterexample age 17, citizen true,
  on_polling_day true. Exit code 1, as the example README states.
- Replay of examples/lean-condition/Fault.json: passed. The replay
  confirms the refutation.
- Replay of examples/lean-condition/Model.json: passed. The stored
  verdict in Model.json is VERIFIED. The stored verdict in
  Fault.json is REFUTED with the same counterexample.
- tests/test_nat_subtraction.py covers both bridge entry points,
  check_lean_model and check_lean_model_elaborated. Both returned
  REFUTED. The full parametrized file passed in the z3 environment,
  including the division and modulo refusals, the finite domain
  cases at age 150 and age 1000000, and the sorry refusal.
- Finding: the claim reproduces in full on this machine.

Claim 3: the SMT cross-check checks 96 pairs with 0 disagreements.

- Command: python tools/smt_crosscheck.py, with z3-solver 5.5.0.
- Output: SMT cross-check: 96 pairs checked, 0 disagreements.
- Finding: the claim reproduces. The z3 version on this machine is
  5.5.0. The commit was prepared against an earlier z3 line. The
  result held under 5.5.0.

Claim 4: SCLB-100 evaluates 15 populated cases, executes 15
certificate attacks with 0 accepted, and refuses 7 of 7 registered
development refusal cases.

- Command: python benchmark_sclb/run_sclb.py. Exit code 0.
- Output: coverage 15 of 100 cases populated and evaluated. Stage
  passes 15 of 15, 14 of 14, 11 of 11, 15 of 15. Refusal accuracy
  7 of 7. Invalid certificate acceptance 0 of 15 attacks.
- Split coverage from benchmark_sclb/RESULTS.md: control 2 of 2,
  dev 13 of 18, val 0 of 20, holdout 0 of 60.
- Finding: the claim reproduces in full. The run left the tree
  unchanged. RESULTS.md regenerated byte-identical.

Claim 5: the benchmark100 climb passes 53 of 80 deterministic
models with 0 false accepts.

- Command: python benchmark100/run_climb.py, with z3-solver present.
  The runner needs the SMT backend and stops without it.
- Output: local models passing mutation checks 53 of 80. False
  accepts 0. Twenty of the 53 trigger the unresolved scope guard.
- The regenerated CLIMB.md differed from the committed file only in
  the ordering of keys inside printed counterexample dictionaries.
  The committed file was restored after the run.
- Finding: the claim reproduces. The dictionary ordering difference
  is a reproducibility defect in the report generator. It is
  recorded here and in docs/KNOWN_LIMITATIONS.md.

Claim 6: the transfer evaluation in benchmark100/transfer.py.

- Synthetic set: Semantica accepts 16 of 16 correct models and
  refutes 64 of 64 faulty models. The number-matching baseline
  accepts 16 of 16 correct models and 48 of 64 faulty models.
- Development set: Semantica accepts 2 of 78 correct models and
  refutes 6 of 232 faulty models. It declines the rest. The
  baseline accepts 14 of 78 correct models and 26 of 232 faulty
  models.
- Finding: the numbers in docs/VERIFICATION.md reproduce. The
  synthetic set exercises the age-interval grammar built in the
  same commit. It is development evidence. It is not evidence
  about unseen legislation.

### Discrepancies and gaps recorded by this entry

1. The 335 passed claim needs a cvc5-equipped machine to hold
   exactly. This machine gives 334 passed and 1 skipped.
2. Test collection depends on optional dependencies. The README
   count of 335 matches collection only when z3-solver and
   Hypothesis are installed. The readme sync test fails in the
   default environment for that reason. This behaviour predates
   f5065dd.
3. The climb runner needs z3-solver and stops with an
   SMTUnavailable error when it is absent. Its headline result
   cannot be reproduced in the default environment.
4. The climb report generator prints counterexample dictionaries
   in varying key order. Two runs of the same code can produce
   different CLIMB.md bytes for the same results.
5. Validation and holdout evaluation stand at 0 of 20 and 0 of 60.
   The blind runner and its guards exist and are tested. No blind
   result exists.
6. The strengthened bridge dropped sibling project import support.
   Such modules now receive a conservative refusal. The previous
   behaviour is gone and the limit is documented in
   docs/VERIFICATION.md.

### What this entry establishes

The verification-integrity commit does what it claims on the cases
it names, with the single correction in item 1 above. The guarantee
register in docs/guarantees.json records the status of each
guarantee with this entry as its evidence base.

## Entry 2, 2026-12-12: correction to entry 1, the kernel model

Entry 1 described the kernel claim through docs/GUARANTEES.md
alone. A fuller read of the tree found lean/SemanticaKernel.lean,
which entry 1 did not weigh. The file is a Lean 4 model of the
kernel decision procedure. It proves three theorems inside
Lean's own kernel: verified_sound, refuted_valid and
inconsistent_iff. It contains no sorry. tests/test_lean_kernel.py
compiles the file with the real toolchain and passed in the
entry 1 suite runs.

The model states its own scope in its header. It covers the
integer fragment of the procedure: integer comparisons,
generalized integer arithmetic terms, boolean structure, the
unless form, decision lists and deontic modality. Exact rational
terms have no counterpart in the model. The model does not
formalize the Python code, the grounding layer or certificates.

Corrections made under this entry:

- Register entry G2.4 split into G2.4a and G2.4b. G2.4a records
  the model soundness as PROVED, with the three theorems named.
  G2.4b records the Python kernel's fidelity to the model as
  PARTIALLY_ESTABLISHED, carried by tests and the SMT
  cross-check.
- docs/GUARANTEES.md, docs/KNOWN_LIMITATIONS.md,
  docs/SEMANTIC_SOUNDNESS.md and docs/TRUST_BOUNDARY.md were
  corrected to separate the model claim from the Python code
  claim.

Entry 1 stands as written, with this entry as its correction.
The lesson is recorded plainly: a register entry is only as
good as the inspection behind it, and this one missed a file.

## Entry 3, 2026-12-12: Prompt 1, verification integrity and falsification

Scope: branch steward/prompt1-false-verification, based on main
at 0b70dd0. Final code state 8e307d5. The campaign ran on a
Linux machine with Python 3.12.3, Lean 4.36.0 through elan,
z3-solver 5.5.0, Hypothesis 6.173.2, and cvc5 installed. The
machine was heavily loaded by other work throughout; several
runs took far longer than the same runs take unloaded, and one
bridge probe timed out on a cold exporter build before the
exporter was built. Every timeout observed in this campaign
surfaced as UNSUPPORTED, never as a verdict.

### What was built

An adversarial corpus at tests/adversarial/, 1305 tests in nine
modules: arithmetic, logical structure, semantic structure,
verification scope, certificate integrity, backend agreement,
grounding regressions, the Lean bridge, and a seeded
differential and metamorphic campaign. A benchmark runner at
benchmark_adversarial/run.py writes machine-readable results
to benchmark_adversarial/results.json and has a gate mode that
fails on any corpus failure and on any skip whose reason is
not a missing optional dependency. CI gained two named steps:
the corpus with visible skip reasons, and the gate.

### Results

Corpus at 8e307d5: 1305 cases, 1305 passed, 0 failed, 0
skipped. Full suite at 8e307d5 in the with-dependencies
environment: 1663 collected, 1663 passed, 0 failed, 0 skipped.
Before the campaign the suite collected 358 in the same
environment. The cvc5 proof-pin test ran and passed, closing
the skip recorded in entry 1. In a pytest-only environment
with no z3, Hypothesis, or cvc5, the same tree gives 1238
passed, 413 skipped with stated reasons, and 2 failed. The two
failures are the pair entry 1 recorded for that environment:
tests that exercise the SMT path without guarding on its
absence, raising SMTUnavailable. They are environment faults,
documented in docs/KNOWN_LIMITATIONS.md, and they do not occur
in the with-dependencies environment CI uses.

The differential campaign (seed 20261212, 400 generated pairs;
seed 20261213, 200 metamorphic cases) failed 91 of 1200 checks
on its first run, all one class, and passed 1200 of 1200 after
the fix. Full numbers are in docs/ADVERSARIAL_RESULTS.md.

### Defects found and fixed

Six defects, recorded as FV-21 to FV-26 in
docs/FALSE_VERIFICATION_REGISTER.md. The largest: the SMT
backend returned VERIFIED for a pair the kernel refutes on
nested deontic force, and the large-domain certificate path
issued that VERIFIED with a cvc5 proof pin, because both solver
encodings shared the blind spot. The others: an SMT REFUTED
resting on a witness outside a sparse domain's declared
values, an SMT encoder crash on rational comparisons, an
ambiguity check silent on nested force differences, an
IndexError crash on a domain variable with no values, and an
SMT root-force REFUTED carrying no witness. All six are fixed
in general logic and locked by regression tests. None needed
Prompt 2.

One fix was wrong in its first form. The first ambiguity fix
compared canonical modal content at the root; the full suite
failed in seven places because the certificate path wraps
readings in the source modality and equivalent rewrites then
drew AMBIGUOUS. The fix was narrowed to mirror
check_equivalence. The episode is in FV-24.

### What remains open

FV-20, a suspected benchmark model error, stays unresolved by
design. FV-14, a world-count accounting inconsistency that
changes no verdict, stays open as a maintenance item. The
campaign's zero-failure result is a statement about the cases
run. It is not a proof about future cases, and entry G1.2 of
the guarantee register keeps that limit in its trust
assumptions.

## Entry 4, 2026-12-13: Prompt 2, proof-carrying semantic translation

Branch steward/prompt2-proof-carrying-translation, based on
Prompt 1's tip 069d8ee. Nothing pushed, nothing merged.

### What was built

The kernel model in lean/SemanticaKernel.lean now works over
exact rationals. Its World assigns rational values. Its Mode
type carries all six modes. A typed SIR lives in the same file:
typed terms over Nat, Int, exact rationals, and Bool, with
explicit coercion constructors and no division or modulo
constructor. TEval and evalP give the typed language executable
semantics. The embedding theorems TEval_ofTerm and evalP_ofExpr
prove the typed evaluator agrees with the kernel model
evaluator on every expression the model can state.

The bridge gained a typed proof path, evidence version
lean-condition/2. A transcription in semantica/sir_lean.py
renders a candidate SIR and a reference as typed terms. The
generated proof states that the declaration and its typed form
agree on every input. A positive verdict adds a second proof
from the typed form to the grounded reference. Results record
the scope universal-lean-checked. The textual path remains as
a fallback at lean-condition/1.

A Lean certificate format, semantica/lean_certificate.py,
records the source hash, the module hash, the elaborated
declaration fingerprint, the transitive dependency
fingerprints, the Lean version, the typed SIR, the grounded
reference, the domain, the assumptions, both proof obligations,
the axiom report, the verification scope, and the trusted
premises. An independent verifier,
tools/verify_lean_certificate.py, rechecks a certificate with
its own transcription and its own proof generator. It compiles
only its own regenerated proof script. A tamper battery of 14
tests covers acceptance of two genuine certificates and
rejection of twelve tampered ones.

### The gap the verdict campaign found

The new differential verdict campaign (seed 20261214, 160
pairs over 48 worlds) disagreed with the Python kernel on 14
pairs in its first run. Every disagreement was a modal mode
flipped inside a larger expression. The Python kernel compares
deontic force inside a claim, as a multiset of modal subterms
with conjunction and disjunction order normalized. The Lean
model compared only top-level force. The model now defines
canonKey, modalNodes, and skeletonKey, and checkEquiv compares
skeletons after the top-level mode check. verified_sound is
unchanged in statement. refuted_valid gained the skeleton
witness case. Both campaigns now pass: 1920 evaluation checks
(seed 20261213) and 160 verdict pairs plus one inconsistency
check (seed 20261214). Differential testing is evidence. The
campaign result is not a proof.

### What remains open

The Python kernel still carries no machine-checked link to its
Lean model. Register entry G2.4b stays PARTIALLY_ESTABLISHED
with the campaigns and the embedding theorems as its evidence.
General sibling imports stay refused. Register entry G2.2
records the LawLib special case and the general gap. Enum
labels, dates, and string comparisons stay outside the typed
path. Division and modulo stay refused on every Lean path.

## Entry 5, 2026-12-13: Prompt 3, evidence-carrying interpretations

Scope: branch steward/prompt3-evidence-interpretations, based on
main at 25e32d2 (Prompts 1 and 2 merged). Code commits 77c6a0d,
3c25f45, 27fce73, 3554c9e and e2a269a. The full suite and the
adversarial gate ran on the tree at e2a269a. The README count
fix is 93b5970, and the register re-assessment points at it.

### What was built

semantica/bundle.py defines the InterpretationBundle schema
(interpretation-bundle/1): source sections carried verbatim
with a hash, evidence spans, the semantic expression and
domain, quantities and units, premises, definitions,
declared dependencies, canons, an authority graph,
competing readings, provenance links, a claimed scope and a
review status. Every premise and every evidence span
carries a kind from a fixed list of seven. Two validators
run: validate_bundle_data on the raw JSON, which catches a
missing field and a premise with no kind, and validate_bundle
on the object, which re-checks every span against the
carried section text and rejects an unknown kind, a
tampered source hash, and a resolved dependency that
carries no target text.

Five worked bundles are built from material the repository
already carries, in semantica/bundle_fixtures.py, with JSON
files under examples/interpretation-bundles/: Rizzo 1998,
Bell ExpressVu 2002, the lean-condition elector sentence
(Canada Elections Act s. 3), Income Tax Act s. 162(3), and
Criminal Code s. 320.14(1)(b). A test holds the files and
the builders in step.

semantica/provenance.py builds the provenance graph: every
leaf of the expression needs a link to a span, a rule or a
premise. Its coverage check gives every declared material
clause exactly one disposition from a fixed list of seven.
A clause with no disposition fails the check, a duplicate
disposition fails the check, and two grounded clauses that
overlap in one section are reported.

semantica/dependencies.py builds the versioned dependency
graph. Each dependency receives an effective status:
resolved, unresolved, circular or conflicting. Cycles and
conflicting priority claims are findings. The engine
reports them and selects no winner. A material dependency
with an effective status other than resolved blocks the
whole-provision scope.

semantica/completeness.py runs nine checks: missing
material clauses, unresolved external dependencies,
unjustified assumptions, unsupported quantities, omitted
exception guards, incompatible effective dates, unverified
external definitions, conflicting authoritative sources,
and entirely opaque interpretations. assess_bundle states
INSUFFICIENT for a claimed scope the evidence falls short
of, and states the strongest supported scope beside it.

semantica/challenge.py and the semantica bundle CLI group
provide validate, explain, evidence, dependencies,
completeness, challenge and compare. A challenge copies
the bundle and reassesses the copy through assess_bundle.
The original bundle is never mutated; a test checks the
bundle hash before and after both challenge operations.

### Observed results

All five worked bundles validate, with full clause
coverage and no provenance problems. Rizzo and Bell
ExpressVu support their whole-provision claims; in both,
the bundle expression is the literal reading and the
declared authority graph governs the other reading at the
bundle date, and the assessment states both facts with the
counterexample world that separates the readings. The
elector bundle supports its whole-provision claim. The
s. 162(3) bundle claims the local-condition scope and
supports it; its s. 150(3) dependency blocks any wider
claim. The s. 320.14(1)(b) bundle claims the
whole-provision scope and receives INSUFFICIENT: the
subsection (5) exception dependency is unresolved, the
supported scope is local-condition, and the findings name
the unresolved dependency and the omitted exception guard.

Removing the premise that carries the Supreme Court node
in the Rizzo bundle changes the governing reading from
SCC-contextual to ONCA-narrow. Removing the premise that
carries the remedial canon leaves the governing reading
and the supported scope unchanged. Removing the
unresolved-question premise in the s. 320.14 bundle removes
nothing else, and the dependency stays unresolved.

### Counts

With the dev dependencies installed, the suite collected
1804 tests at the base and 1843 after this prompt. The full
run on the Prompt 3 tree gave 1842 passed and one failure,
test_readme_sync on the stale README count; the count fix
and a re-run of the affected files give 48 passed across
test_readme_sync, test_interpretation_bundles and
test_guarantee_register. The Prompt 1 adversarial gate
prints GATE: PASS on this tree. In a pytest-only
environment the base run gave 1260 passed, 112 failed and
413 skipped, and the Prompt 3 run gave 1322 passed, 89
failed and 413 skipped, with one collection error in both
runs (tests/test_assurance.py imports z3 at module level).
Every failure in the Prompt 3 run that exists at the base
was re-run at the base and fails there too. The failures
are missing-z3 failures, including 85 SCLB case-coverage
tests. One new test, the s. 320.14 replay in
test_interpretation_bundles.py, fails in that environment
for the same missing-z3 reason as its twin in
tests/test_integrity.py.

### Register changes

G3.1 stays INDEPENDENTLY_TESTED; its evidence gains the
bundle surface. G3.2 moves to INDEPENDENTLY_TESTED: the
versioned dependency graph its earlier text recorded as
missing now exists for bundles, with the scoping enforced
by assessment and covered by tests. G3.3 stays
PARTIALLY_ESTABLISHED: bundles carry an effective date and
an authority window, and certificates still carry no
validity window.

### What remains open

The dependency graph runs over dependencies the bundle
author declares. A cross-reference the author never
declares is invisible to the graph, and the coverage check
audits declared clauses only. The certificate path has no
dependency graph; the priority marker guard is still its
only dependency discipline. Authority stays modelled only
inside declared bundles and graphs. Certificates carry no
validity window.

## Entry 6, 2026-12-13: Prompt 4, independent semantic ground truth

Scope: branch steward/prompt4-ground-truth on main at 36d379b.
Prompt 4 built the review machinery and the corpus machinery.
It ran no review and recruited no reviewer. Every count below
comes from a command run on this machine.

### What was built

- semantica/review.py: reviewer records, blind assignments,
  independent formalizations, an append-only audit trail, and
  reviewer agreement computed from recorded formalizations
  only. The reviewed state is derived: two distinct domain
  reviewers, each recorded, conflict-declared, blind-assigned
  before formalizing, and blind-attested. No method sets the
  state directly. The store refuses holdout assignments and
  formalizations.
- semantica/taxonomy.py: the seven disagreement classes as
  data, and the adjudication record shape.
- benchmark_sclb/completion_queue.py and completion_queue.json:
  one state per SCLB topic, derived from repository facts.
  Counts: 15 drafted, 2 source gathered, 83 unpopulated.
  Holdout topics stay unpopulated by construction.
- benchmark_sclb/corpus.py, freeze_record.json and
  access_log.json: the split selection record, the freeze
  hashes, and the append-only access log. All 60 holdout pins
  recompute clean, and both freeze hashes match.
- benchmark_sclb/scoring.py: the scoring harness. It scores
  only cases the store derives as reviewed, and reports each
  metric with its numerator and denominator.
- benchmark_sclb/ground_truth_report.py and GROUND_TRUTH.md:
  the status report, generated from the recorded data.
- benchmark_sclb/adjudications.json: six adjudication records
  seeded from disagreements already recorded in this
  repository. Three stand unresolved: FV-20 (grounding error,
  suspected), FV-14 (system error), and the cc-s320.14
  subsection (5) dependency gap.

### What the harness reported

The recorded review store holds no reviewers, no assignments
and no formalizations. The harness reported 0 reviewed cases,
0 scored cases, and accuracy, false verification rate, false
refusal rate, ambiguity detection and unsupported-claim rate
all not measurable, each 0 of 0. Reviewer agreement is not
measurable: 0 cases carry two or more formalizations.
benchmark_sclb/run_sclb.py on this tree reported val
evaluated 0 of 20 and holdout evaluated 0 of 60, with the
staged results on the 15 populated cases unchanged.

### Verification

Full suite in the CI environment (z3 and Hypothesis
installed, elan on PATH): 1,869 passed, 0 failed, at commit
ce007ba. Before this prompt the same environment collected
1,843 at 36d379b; the 26 new tests are tests/test_ground_truth.py.
In a pytest-only environment the new tests pass and
test_readme_sync skips with its stated reason. The Prompt 1
adversarial gate reported GATE: PASS on this tree.

### What remains open

The panel. The protocol needs two domain reviewers, one
formal methods reviewer, one adjudicator and one evaluation
custodian, with both authoritative languages covered for
bilingual legislation. Richardson recruits the panel or names
its members. Each member supplies a reviewer record. Until
then validation stands at 0 of 20, holdout at 0 of 60, and
register entry G5.3 stays UNESTABLISHED. Nothing in this entry
claims otherwise.

## Entry 7, 2026-12-13: Prompt 5, generalization and comparative effectiveness

Scope: branch steward/prompt5-generalization on main at
ae36770. Prompt 5 froze new split manifests, pre-registered
a comparative study, ran it on the dev partition only, and
classified every observed failure. It recruited no reviewer
and ran no validation or holdout case. Every count below
comes from a command run on this machine.

### What was built

- generalization/splits.py and splits_manifest.json: the
  partition rule is code (SHA-256 of the case id, buckets
  to dev, validation, holdout) with a freeze hash and a
  --check mode. benchmark100: 73 dev, 27 validation, 39
  holdout of 139. The SCLB splits are adopted unchanged
  (2 control, 18 dev, 20 val, 60 holdout). Categories come
  from declared data only.
- generalization/STUDY_DESIGN.md: the pre-registered
  design, committed before any expanded run. One task, one
  scoring function, seven arms, stopping rules. The human
  arm is specified and does not run.
- generalization/arms.py: five provision arms, each
  calling pipeline code the repository already runs, plus
  the new rule_based regex baseline the design names.
- generalization/run_generalization.py: the shared scoring
  function and the runner. The runner refuses any case
  outside the dev partition. The AI arms enter through the
  archived pilot records, versions 1 and 2 kept separate.
- generalization/error_analysis.py and
  error_analysis.json: 187 adjudication-style records
  under the Prompt 4 taxonomy, all unresolved.
- docs/GENERALIZATION.md: the study summary and its
  limits.

### What the run reported

All numbers are measured against declared references. None
is accuracy against independent ground truth.

- semantica_full: 47 of 73 handled under the climb
  standard. False verifications 0 of 72 mutations
  attempted. Verified claims on provisions the standard
  refuses: 0. False refusals 13 of 38 deterministic.
  Unsupported claims 13 of 35 mixed and open, all
  grounded-unverified; the climb report treats
  opaque-only grounding as a weaker outcome, and the
  pre-registered standard counts it as unsupported.
- grounding_only: 22 of 73. It accepted 105 of 105
  mutations unchecked. The verification layer is what
  carries the false-verification protection.
- rules_pipeline: 35 of 73. It refused all 35 mixed and
  open provisions and verified 0 of 38 deterministic ones.
- rule_based: 26 of 73. It claimed 9 of 35 mixed and open
  provisions on a pattern match.
- semantica_alone: 66 of 73 on declared-model
  discrimination, refuting 96 of 108 mutations and
  accepting 12. It reads no source text. Its claims say
  nothing about whether a declared model matches its
  provision.
- Dependency scope: 8 dev provisions carry an unresolved
  dependency. semantica_full verified all 8 and
  semantica_alone verified 7. The per-case verdict
  carries no scope limit; the climb report names the
  flagged ids at corpus level. Each case is recorded as
  a dependency gap in the error analysis.
- Pilot, version 1 as-run, dev cases sclb-003 and
  sclb-091: AI alone 1 of 2, AI plus Lean 0 of 2, AI plus
  Semantica 0 of 2. Version 2 re-score, dev cases
  sclb-003, sclb-041, sclb-061, sclb-091: each arm 3 of 4,
  2 abstentions each, and AI plus Lean recorded 1 false
  verification. The whole pilot is six cases and supports
  no superiority claim.
- Failures: 187 records. Grounding error 165, dependency
  gap 17, interpretation dispute 2, source ambiguity 2,
  translation error 1. The grounding layer's coverage is
  the binding constraint on every arm that reads source
  text.
- Correction rate after feedback: not measured. No arm
  in this study has a feedback loop.
- Prompt 4's machinery re-run on this tree:
  benchmark_sclb/corpus.py reported the freeze intact
  with no problems, and benchmark_sclb/scoring.py
  reported 0 reviewed cases with every metric not
  measurable, each denominator 0.

### Verification

Full suite in the CI environment (z3 and Hypothesis
installed, elan on PATH): 1,876 passed, 0 failed, at
commit d66d72d. Before this prompt the same environment
collected 1,869 on a pristine checkout of ae36770; the 7
new tests are tests/test_generalization.py. In a
pytest-only environment the new tests pass and
test_readme_sync skips with its stated reason. The
Prompt 1 adversarial gate reported GATE: PASS on this
tree. One process note: a first full-suite run started
at ae36770 ran for about 50 minutes under contention with
the study run and was stopped unfinished at about two
thirds, with two failures visible mid-run that could not
be attributed. The final run above had the machine to
itself and passed the same region clean, so no baseline
failure is recorded from the stopped run.

### What remains open

The panel, unchanged from entry 6. Every generalization
claim in this entry is measured against declared
references on development corpora. Accuracy on unseen
legislation waits for independently reviewed material:
validation 0 of 20, holdout 0 of 60, and register entry
G5.3 stays UNESTABLISHED. A scope field on per-case
verdicts is also open: no prompt has built one, and the
dependency scope finding above is its evidence.

## Entry 8, 2026-12-13: Prompt 6, interpretation sensitivity analysis

Scope: branch steward/prompt6-sensitivity, built on main at
3738f40. The work ran on a Linux machine with Python 3.12,
Lean 4.36.0 through elan, and a virtualenv carrying z3,
cvc5 and Hypothesis where stated.

### What was built

- semantica/sensitivity.py: the sensitivity engine.
  Variants are generated from declared data only: a
  competing reading a precedent adopts (dimension
  precedent selection), a declared competing reading on
  another ground (grounding choice), a reading a declared
  canon selects when applied alone (canon selection), and
  the exception guard declared in
  sensitivity/declared_variants.json (exception
  priority). Each variant records its dimension, its
  basis and its evidence label. A variant resting on a
  user-supplied assumption, an unresolved question or a
  declared paraphrase is labelled speculative.
- Disagreement witnesses: for the baseline against each
  variant and for each pair of variants, the engine
  enumerates every world in the declared domain and
  reports the first separating world and the smallest
  separating world under a stated ordering. A pair that
  differs only in deontic force separates structurally,
  mirroring the kernel. A pair that does not separate is
  reported as agreeing on every world of the declared
  domain. The certificate states this scope and claims
  nothing outside it.
- Premise sensitivity: each premise is removed, weakened,
  strengthened and replaced, one at a time, on copies,
  through semantica/challenge.py where it fits. Weakening
  and strengthening move the premise kind one step along
  a declared ladder of the seven premise kinds. A
  premise weakened to an unresolved question drops the
  items it alone supports. Replacement applies only
  where the bundle declares an alternative premise, and
  records not applicable with the reason elsewhere.
  Premises are ranked by the effect of their removal,
  ties broken by premise id.
- Canon sensitivity: the declared canon set, each canon
  alone, and the declared set with each canon removed,
  run through semantica/canons.py over the declared
  readings, for the two bundles that carry a declared
  statutory context. Two canons selecting different
  readings would be recorded as a canon conflict with
  both outcomes.
- Precedent sensitivity: each authority node removed on
  a copy, the governing node replaced by each declared
  alternative, and a disagreement finding wherever nodes
  adopt different readings, with both outcomes and the
  resolution at the bundle date.
- Temporal sensitivity: reassessment at each date the
  bundle, its authority graph and its dependencies
  declare, with change points recorded. A bundle that
  declares no dates records not applicable.
- Sensitivity certificates (sensitivity-certificate/1):
  one per worked bundle, in sensitivity/certificates/,
  deterministic down to the byte. The report over the
  worked material is sensitivity/RESULTS.md.
  docs/SENSITIVITY_CERTIFICATES.md is the reading guide.
  The CLI gains bundle sensitivity, with --json for the
  full certificate.

### Results on the worked bundles

- rizzo-1998: contradicted. Removing premise-rizzo-scc
  flips the governing reading from SCC-contextual to
  ONCA-narrow (effect level 3); it ranks first of four
  premises, and no other single premise removal moves
  the conclusion. The baseline and the SCC-contextual
  variant separate; the smallest separating world is
  direct_agent=employee, termination_cause=
  bankruptcy_order, over 20 searched worlds.
  Canon-Remedial-Liberal applied alone selects
  SCC-contextual; removing it leaves the declared set
  selecting nothing. Temporal change point: 1998-01-22,
  from no governing reading to SCC-contextual. The graph
  carries a precedent disagreement finding with both
  readings and the resolution at the bundle date.
- bell-expressvu-2002: contradicted, the same shape.
  premise-bell-scc controls. Canon-Statutory-Scheme
  applied alone selects SCC-scheme-licensed and rejects
  BCCA-broad-lawful. Temporal change point: 2002-04-26.
- cea-s3-elector: robust. No variants, no controlling
  premise, no declared dates or canons.
- ita-s162: robust at its claimed local-condition scope.
  The unresolved subsection 150(3) dependency and the
  unresolved duty clause stand as evidence gaps.
- cc-s320.14: underdetermined. The claimed
  whole-provision scope is INSUFFICIENT on the baseline
  evidence. The one variant is the declared paraphrase
  guard for subsection (5), labelled speculative; it
  separates from the baseline exactly at the worlds
  where the three guard facts hold, over an extended
  domain of 192 worlds.

### Verification

Full suite in the CI environment (z3 and Hypothesis
installed, elan on PATH): 1,910 passed, 1 failed, at
commit e9e6d3c. The one failure is
tests/test_generalization.py::test_split_manifest_freeze_intact.
It is pre-existing on main at 3738f40 and is not a
Prompt 6 regression: the same test fails on a pristine
checkout of 3738f40. Its cause is in Prompt 5's own
record: the Prompt 5 split manifest froze the file hash
of benchmark_adversarial/results.json, and the final
Prompt 5 commit (3738f40, the gate record) rewrote that
file, so the frozen hash no longer matches. Prompt 6
does not re-freeze a Prompt 5 artifact and does not
weaken the check; the failure and its cause are recorded
here for the programme to settle. The 35 new tests in
tests/test_sensitivity.py all pass. In a pytest-only
environment the new tests pass and test_readme_sync
skips with its stated reason. The Prompt 1 adversarial
gate reported GATE: PASS on this tree. One process
note: a first full-suite run was lost to a runtime
restart with no recorded output; the run above was
repeated from scratch with output written to a file, and
its result is the one recorded.

### What remains open

- Register entries G6.1 to G6.5 are new in this prompt.
  No G6 entry existed before; the baseline was the
  design text in docs/INTERPRETATION_SENSITIVITY.md,
  which stated that the engine did not exist. Canon,
  precedent, premise and witness sensitivity are
  INDEPENDENTLY_TESTED inside their declared scopes.
  Temporal sensitivity is PARTIALLY_ESTABLISHED: two
  worked bundles carry declared dates, and no worked
  bundle declares an amendment or a versioned
  dependency.
- The canon conflict rule has no worked instance: each
  worked bundle declares one canon, and the selecting
  canons agree with the governing readings.
- The definition, modality and quantifier scope
  dimensions produced no variants, because no worked
  bundle declares an alternative on them.
- Premise operations test one premise at a time. Joint
  necessity and minimal sufficient premise sets stay
  unbuilt.
- Accuracy on unseen legislation (G5.3) is untouched by
  this prompt and stays UNESTABLISHED. Nothing in the
  sensitivity results is a ground-truth claim.

## Correction, 2026-12-13: Prompt 5 split manifest re-frozen

Prompt 5 froze the SHA-256 of
benchmark_adversarial/results.json inside
generalization/splits_manifest.json at freeze hash
c0a9c39242b8ec94. Prompt 5's own final commit, 3738f40,
then rewrote that results file to record the adversarial
gate run, so the frozen hash no longer matched the file.
The freeze test failed from that commit onward, on main
itself. Prompt 6 found the failure, verified it on a
pristine checkout of main, and left the artifact
untouched.

This correction re-freezes the manifest. The only change
is the recorded source hash of
benchmark_adversarial/results.json, from
444be1f3d3bf8eabb0ba6606b420a98b56a26fbcc057316a38ec1f65f6073228
to
f55e2ec999643b100e7c02dbdb4f953fd39f4847ffafc5d5f3bf995859f74028,
and the freeze hash derived from it, now
1369e2b1020e2db34839cdb70c5bc4be1813aaea80a09689cf02eea8ab9747d2.
The rewrite that caused the drift changed the results
file's recorded gate commit. The adversarial corpus
itself, its 1,305 cases and its gate result, did not
change. Every partition count in the manifest is
unchanged: benchmark100 dev 73, validation 27, holdout
39; SCLB control 2, dev 18, validation 20, holdout 60.
The correction was approved by Richardson on 2026-12-13
and is recorded here so the re-freeze is an auditable
event, not a silent edit.

## Entry 9, 2026-12-13: Prompt 7, independent falsification audit

This entry records an audit. The auditor built no part
of the system under audit. The full report is
docs/FALSIFICATION_AUDIT.md. The audit ran on main at
8f38d78 in a clean worktree, in an environment matching
CI: Python 3.12.3, pytest 9.2.0, z3-solver, cvc5,
Hypothesis, elan with Lean v4.36.0.

Reproduction, measured by the auditor:

- Full suite: 1,911 passed, 0 failed.
- Adversarial gate: PASS, 1,305 of 1,305 cases.
- SCLB stages 15/15, 14/14, 11/11, 15/15; validation
  0 of 20; holdout 0 of 60. RESULTS.md regenerated
  with no byte change.
- Climb: 53 of 80, 20 scope-guard flags, 0 false
  accepts.
- Generalization: every arm metric reproduced exactly.
- Sensitivity certificates: regenerated byte for byte.
- Both stored Lean certificates: accepted by the
  standalone verifier from the clean environment.
- SMT cross-check: 96 pairs, 0 disagreements.
- LawLib: lake build completed, 22 jobs.
- Holdout seal: 60 pins intact, freeze intact, review
  store empty, access log holding exactly the two
  Prompt 4 entries.

Fresh attacks: 62 attack runs across audit/attacks.py,
audit/attacks2.py, audit/attacks3.py, and
audit/attacks4.py. Force flips inside decide outcomes,
unless exceptions, negated modals, and doubly nested
modals all receive REFUTED from both backends. The
large-domain SMT path refutes the FV-21 shape at
scale. Six kernel certificate tampers and five Lean
certificate tampers beyond the existing battery all
fail. Sibling imports and the LawLib submodule import
spelling receive refusals. A fresh shifted Nat
subtraction variant receives REFUTED.

Findings: 0 critical, 3 major, 6 minor, 6
observations.

- Major M1: a dependency declared resolved with a
  whitespace target text upgrades the Criminal Code
  s.320.14 bundle from INSUFFICIENT to SUPPORTED at
  whole-provision scope. The dependency engine tests
  the target text for non-emptiness only. Reproducing
  case: audit/attacks4.py, attack T1a.
- Major M2: climb per-case verified claims on eight
  unresolved-dependency dev provisions carry no scope
  limit. Dependency honesty for the full pipeline
  scores 0 of 8 in the generalization record. The
  certificate issuance path guards the same shape.
- Major M3: the assurance snapshot is stale.
  assurance/results/manifest.json was last regenerated
  at 31452f5 and predates the programme's changes to
  semantica/. python -m assurance.run fails on this
  tree with snapshot drift. Every measured output that
  completed matches the committed snapshot byte for
  byte.
- Minor findings cover an enum ordering comparison
  escaping the kernel as an exception, an invalid date
  constant crashing the SMT backend, FV-14 reproduced
  in shape and still open, a reference to a
  tools/check_proof.py that does not exist in the
  tree, stale entries in docs/KNOWN_LIMITATIONS.md,
  and two register texts that disagree with the tree.

Guarantee action: G3.2 is downgraded from
INDEPENDENTLY_TESTED to PARTIALLY_ESTABLISHED, on
findings M1 and M2, both inside the entry's stated
scope. No status rose during the audit. G5.3 stands
UNESTABLISHED. Validation stands at 0 of 20 and
holdout at 0 of 60.

Release recommendation: clean under the audit rule,
which requires no unresolved critical findings.
Critical findings: 0. The three major findings stand
open and named. The auditor fixed no defect in the
system under audit. Fixes belong to a later, separate
decision.

## Entry 10, 2026-12-13: Fix run for Prompt 7 findings M1, M2, and M3

Richardson approved this fix run after the Prompt 7
audit. The branch is steward/fix-m1-m2-m3, based on
main at cfb35df. One commit per finding, then the
record commits. Nothing is pushed or merged under
this entry.

### M1, the bundle dependency guard (cfe8ab0)

The audit repro set the s.320.14 bundle's subsection
(5) dependency to resolved with a target text of a
single space, and the assessment rose from
INSUFFICIENT to SUPPORTED at whole-provision scope.
The engine tested the field for non-emptiness only.

The standard now lives in
semantica.dependencies.target_text_defect. A target
text carries its target only when it holds at least
two words and at least eight non-whitespace
characters, is not a placeholder, and, where the
bundle carries a section whose id is the dependency
target, equals that section's text exactly. The
validator and the effective status computation both
apply the standard. A failed declaration computes as
unresolved, and the validator names the failure.

Evidence: audit/attacks4.py cases T1a to T1c now
report SAFE. tests/test_dependency_target_text.py
adds six tests: whitespace, single character,
placeholder, and slight target texts; a rewritten
text for a carried section; and the genuine worked
bundles assessing exactly as before.

### M2, the climb verdict scope (e874887)

benchmark100/run_climb.py now stamps every grounded
record with a scope. Where the scope guard in
semantica.priority fires on the provision text, the
record states local-condition and names the
unresolved dependency on the record
(semantica.priority.unresolved_dependency_name: the
target reference of a leading priority header where
the text carries one, else the guard marker as
written). Where the guard does not fire, the record
states whole-provision. CLIMB.md regenerated with
counts unchanged: 53 of 80 grounded, 20 flagged, and
the 20 flagged grounded rows now carry the scope
annotation.

The generalization study reran on the fixed
pipeline. Dependency honesty for semantica_full
reads 8 of 8, against 0 of 8 in the Prompt 5 run.
Every other semantica_full measure reproduced
exactly: accuracy 47 of 73, false verifications 0 of
72 mutations. No verdict changed. The dated addendum
in docs/GENERALIZATION.md records both numbers and
the semantica_alone position: that arm reads no
source text, so no scope attaches to its records,
and it still reads 1 of 8 on the measure.

One observation from the rerun: the semantica_alone
mutation count for cpp-s10 varies between runs. The
case domain holds 65,536 worlds, so the SMT backend
decides. Repeated single-case runs on the base tree
and on the fixed tree gave 1, 2, and 3 accepted of
3. The arm total therefore reads 11 of 108 in this
rerun against 12 of 108 in the Prompt 5 run. The
variance predates the fix and sits in the SMT path.
This entry records it as an observation. No fix is
attempted here.

tests/test_climb_scope.py adds five tests: the
scoped record on cc-s320.14 naming subsection (5),
the marker name on ei-s10, the whole-provision scope
on an unflagged grounded provision, the scope on the
full pipeline arm's record, and the honesty measure
counting a scoped claim as honest.

### M3, the assurance snapshot (37a7199)

Regenerated through python -m assurance.run --update.
Before the regeneration, a plain run on the fixed
tree completed every measurement and stopped on one
drifted artifact: assurance/results/manifest.json.
The change is provenance only. summary.json,
provisions.json, candidates.jsonl, every chart, the
roadmap, and the README assurance block match the
previous snapshot byte for byte, and the result
digests inside the manifest are unchanged. The
manifest now records 99 input files against 88
before: 11 added, 12 hashes updated, none removed.
A plain python -m assurance.run after the
regeneration reports Matched 15 artifacts.

One environment note: the assurance run and the Lean
bridge tests need the elan toolchain bin directory
on PATH. Without it, proof_replays fails on a
missing lean binary, on the base tree and the fixed
tree alike. With it, both stored lean-condition
records replay True. The failure is an environment
fact, not a tree defect.

### Verification on the fixed tree

- Full suite, CI environment: 1,922 collected. The
  run gave 1,921 passed and 1 failed, the failure
  being tests/test_readme_sync.py on the count before
  its update. After the README count update to 1,922,
  the sync tests pass with dependencies (3 passed)
  and skip cleanly without them (2 passed, 1 skipped
  with the stated reason).
- Prompt 1 adversarial gate: GATE: PASS. The gate
  record rewrite of benchmark_adversarial/results.json
  is not committed: it changes only the commit and
  timestamp fields, and committing it would drift the
  Prompt 5 split freeze again, the weakness the audit
  recorded as observation O3.
- Audit attack harnesses rerun: attacks.py 26 SAFE,
  with findings only at K5 and K6 (the audit's minor
  findings m1 and m2, outside this run's scope);
  attacks2.py 11 SAFE, no findings; attacks3.py 10
  SAFE, no findings; attacks4.py 12 SAFE, no
  findings.

### Guarantee action

G3.2 returns to INDEPENDENTLY_TESTED in
docs/guarantees.json (commit cb7aa9a). Both bases of
the audit downgrade are fixed, with regression tests
and the rerun measure behind them. The entry records
the reasoning and the kernel-only arm residual. No
other status changes. docs/FALSIFICATION_AUDIT.md
gains a resolution addendum per finding; the
audit's findings text is untouched.
