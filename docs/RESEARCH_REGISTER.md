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
