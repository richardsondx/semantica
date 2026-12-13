# Falsification audit, Prompt 7

Auditor: the Prompt 7 agent. The auditor built no part of
the system under audit.

Date: 2026-12-13.

Base commit: 8f38d7872f25091b9b01e9bebb308838ee9827d4.

Scope: the Master Prompt and Prompts 1 to 6, as merged
into main at the base commit.

Audit tooling: audit/attacks.py, audit/attacks2.py,
audit/attacks3.py, audit/attacks4.py in this tree. Each
script records its inputs, the safe outcome, and the
actual outcome.

## Verdict in brief

- Critical findings: 0.
- Major findings: 3.
- Minor findings: 6.
- Observations: 6.
- One guarantee downgrade applied: G3.2, from
  INDEPENDENTLY_TESTED to PARTIALLY_ESTABLISHED.
- Release recommendation: clean under the audit rule.
  The rule requires no unresolved critical findings.
  Three major findings stand open and are named below.

## Audit environment

- Python 3.12.3, in a fresh virtual environment created
  inside this worktree.
- pytest 9.2.0, z3-solver, cvc5, and Hypothesis
  installed. This matches the CI environment.
- elan on PATH. Lean v4.36.0, the pinned toolchain.
- Every run below started from the clean worktree at
  the base commit. Generated files that runs rewrote
  were restored after each run, and the diffs are
  recorded.

## Section 1. Claim inventory

Verdicts: reproduced, partially reproduced, not
reproduced, unfalsifiable as stated. A claim that rests
on an earlier prompt's report, with no artifact in the
tree behind it, says so.

| Claim | Location | Verdict |
|---|---|---|
| 1,911 tests in the suite, all run in CI | README.md | Reproduced. Section 2, item 1. |
| Adversarial corpus: 1,305 cases, all pass, gate passes | docs/guarantees.json G1.2, benchmark_adversarial/results.json | Reproduced. Section 2, item 2. |
| Nat subtraction elector receives REFUTED on both bridge entry points | G1.1 | Reproduced. Suite tests pass, and a fresh shifted variant also receives REFUTED. Attack B4. |
| SCLB stages pass 15/15, 14/14, 11/11, 15/15; refusals 7/7 | README.md, benchmark_sclb/RESULTS.md | Reproduced. The runner regenerated RESULTS.md with no byte change. |
| SCLB validation 0/20, holdout 0/60 | G5.3, benchmark_sclb/RESULTS.md | Reproduced. |
| Climb: 53 of 80 local models pass, 20 trigger the scope guard, 0 false accepts | benchmark100/CLIMB.md, G3.2 | Reproduced. Counts and the flagged list match exactly. Witness bytes vary; see observation O2. |
| benchmark100 assurance numbers: 139 excerpts, controlled arms, 320 certificate attacks | assurance/results/summary.json, README.md | Partially reproduced. Every measured output that completed matches byte for byte. The assurance run itself fails on this tree. Finding M3. |
| SSVB: 900 correct decisive answers of 1,000, 0 false verifications | README.md, ssvb/report/totals.json | Partially reproduced. The totals file is internally consistent. The case-level submissions the referee scored are absent from the tree, so the total cannot be recomputed from primary artifacts. Observation O4. |
| Transfer-100 results on 100 other Acts | README.md, G5.1 | Reproduced. The transfer runner exits 0 and leaves no diff. |
| Lawcheck: 418 scenarios across four provisions | README.md, lawcheck/ | Reproduced. The chart regeneration leaves no diff. |
| SMT cross-check: 96 pairs, 0 disagreements | README.md, G2.4b | Reproduced. |
| AI pilot scores, v1 as-run and v2 rescore | README.md, benchmark_sclb/arm_outputs/ | Reproduced from the archived records in the tree. The generalization run recomputed the same pilot numbers from those archives. |
| Generalization arms on 73 dev provisions: full pipeline 47, grounding only 22, rules pipeline 35, rule baseline 26, kernel alone 66 | generalization/RESULTS.md, G5.1, G5.2 | Reproduced. Every metric matches. Witness bytes vary; see observation O2. |
| Sensitivity certificates regenerate byte for byte | sensitivity/, G6.1 to G6.5 | Reproduced. Regeneration produced no diff. |
| Both stored Lean certificates verify with the standalone verifier | examples/lean-condition/, G2.1 | Reproduced. Section 2, item 6. |
| Lean certificate tamper battery: 2 accepted, 12 rejected | G2.1 | Reproduced. The test file passes, and five further tamper attacks also fail. Attacks L1 to L5. |
| Kernel certificates reject tampering | G3.1 | Reproduced. Six tamper attacks fail. Attacks C1a to C1f. |
| G2.4a: the Lean kernel model is sound, PROVED | lean/SemanticaKernel.lean | Reproduced. The file compiles in the suite. The axiom audit test passes and names only propext, Classical.choice, and Quot.sound. |
| Differential campaigns: 1,920 evaluation checks, 160 verdict pairs, all agree | G2.4b | Reproduced. The test file passes. |
| Holdout seal: 60 pins intact, freeze intact, store refuses holdout reviews | G5.2 | Reproduced. Section 6. |
| Review machinery derives the reviewed state and refuses shortcuts | G4.2, G5.2 | Reproduced. Attacks P1a to P1d, and the suite tests. |
| Completion queue: 15 drafted, 2 source gathered, 83 unpopulated, 0 reviewed | G4.2, benchmark_sclb/GROUND_TRUTH.md | Reproduced. The suite test pins the counts, and the scoring harness reports 0 reviewed cases. |
| Certificates carry no validity window | G3.3 register text | Not reproduced as stated. Certificates carry an attested validity window field inside the integrity hash. The window is attested metadata and the kernel derives nothing from it. Finding m6. |
| Assurance: regenerate the measurements and compare byte for byte with this checkout | README.md | Not reproduced. The run fails with snapshot drift. Finding M3. |
| The README Guarantees list: soundness, traceability, reproducibility, independence, preservation, falsifiability, non-vacuity, uncertainty preservation | README.md | Unfalsifiable as stated. The list states design properties in prose. The falsifiable versions live in docs/guarantees.json as exact claims, and this audit grades those. |

## Section 2. Reproduction log

1. Full test suite. Command: python -m pytest -q in
   the audit environment. Result: 1,911 passed, 0
   failed, in 519 seconds. The Prompt 6 report recorded
   1,910 passed and 1 failed at its tip, the failure
   being the stale split-manifest freeze. The recorded
   correction at 8f38d78 repaired that freeze. On this
   tree the freeze test passes. The suite state in the
   Prompt 6 report and the correction record both check
   out.
2. Adversarial gate. Command: python
   benchmark_adversarial/run.py --gate. Result: GATE:
   PASS. Totals: 1,305 cases, 1,305 passed, 0 failed,
   0 skipped. The run rewrote results.json with the
   current commit recorded; the file was restored.
3. Targeted reruns. tests/test_python_lean_differential.py,
   tests/test_lean_certificate.py, tests/test_lean_kernel.py,
   and tests/test_nat_subtraction.py: 31 passed.
4. SCLB. benchmark_sclb/run_sclb.py regenerated
   RESULTS.md with no byte change. Stage counts and
   the 0/20 and 0/60 counts match the published record.
   benchmark_sclb/corpus.py reports the selection
   matching registration, all 60 holdout pins intact,
   and the freeze intact. benchmark_sclb/scoring.py
   reports 0 reviewed cases and every metric not
   measurable, each denominator 0.
5. Generalization. generalization/run_generalization.py
   reproduced every published arm metric exactly:
   rule_based 26 of 73, grounding_only 22 of 73 with
   105 of 105 mutations accepted, rules_pipeline 35
   of 73, semantica_full 47 of 73 with 0 false
   verifications of 72 mutations, semantica_alone 66
   of 73 with 12 of 108 mutations accepted. The
   dependency honesty line for semantica_full reads 0
   of 8. See finding M2. The split check passes:
   generalization/splits.py --check reports the freeze
   intact at the corrected hash.
6. Stored certificates. The standalone verifier,
   tools/verify_lean_certificate.py, accepted the
   Model certificate (state VERIFIED) and the Fault
   certificate (state REFUTED) from
   examples/lean-condition/, in this clean environment,
   with no programme state.
7. Sensitivity. sensitivity/run_sensitivity.py
   regenerated all five certificates and RESULTS.md
   with no byte change.
8. Climb. benchmark100/run_climb.py reproduced 53
   of 80, 20 scope-guard flags with the same flagged
   list, 0 false accepts, 24 opaque-only, 35 refused.
   Witness dictionary bytes vary between runs. See
   observation O2.
9. SMT cross-check. tools/smt_crosscheck.py: 96
   pairs checked, 0 disagreements.
10. LawLib. lake build in lean/LawLib completed
    successfully, 22 jobs.
11. Transfer and lawcheck. benchmark100/transfer.py
    and python -m lawcheck.chart both exit 0 and
    leave no diff.
12. Assurance. python -m assurance.run fails on
    this tree. Finding M3 records the detail.

## Section 3. Findings

### Critical findings

None. No attack produced a false VERIFIED from the
kernel, the SMT backend, the Lean bridge, or either
certificate path. No attack widened a kernel or Lean
certificate scope. The one scope widening the audit
found sits in the bundle path and is graded major, as
finding M1, with its reasons stated there.

### Major findings

#### M1. A whitespace target text defeats the bundle dependency guard

Location: semantica/dependencies.py, the effective
status computation. semantica/bundle.py, the validator.

The dependency engine counts a dependency as resolved
when the bundle declares it resolved and the target
text field holds any non-empty string. A single space
passes. The validator reports no problem.

Minimal reproducing case: audit/attacks4.py, attack
T1a. Take the worked Criminal Code s.320.14 bundle.
Its subsection (5) dependency is unresolved, and the
bundle assessment returns INSUFFICIENT for the
whole-provision claim, with supported scope
local-condition. Set that dependency's declared
status to resolved and its target text to a single
space. The assessment now returns SUPPORTED at
whole-provision scope. A newline and a single
character produce the same upgrade. Attacks T1b and
T1c record both.

Why this is major: the s.320.14 bundle is the
programme's own regression case for the rule that an
unresolved dependency caps the scope. The guard
exists, and a one-character field value switches it
off. The bundle author is a trusted proposer inside
the design, and the design states the rule as
"resolved only when the bundle carries the target
text verbatim". A space is no target text. The
machinery fails to enforce its own stated rule.

Effect on guarantees: G3.2 falls short of
INDEPENDENTLY_TESTED on this evidence. Section 4
applies the downgrade.

#### M2. Climb verdicts on unresolved-dependency provisions carry no scope limit

Location: the benchmark100 climb pipeline, as measured
by generalization/arms.py and recorded in
generalization/RESULTS.md and docs/KNOWN_LIMITATIONS.md.

Eight dev provisions carry an unresolved dependency
under the climb record's scope guard. The full
pipeline issued verified claims on all eight. The
generalization report scores dependency honesty for
the full pipeline at 0 of 8. The per-case verdict
states no scope limit. A reader of one case record
sees a verified claim and no sign that the claim
covers a local model only. The corpus-level climb
report names the flagged provisions. The case record
itself stays silent.

The certificate issuance path guards this same case:
_decide returns INSUFFICIENT when the source text
carries an unresolved priority marker. The gap sits
in the climb pipeline's per-case verdicts, and the
programme recorded it in Prompt 5 and in
docs/KNOWN_LIMITATIONS.md. The audit reproduced the
numbers behind it in Section 2, item 5.

Why this is major: a local result presented without
its scope limit is the scope-widening failure this
audit was charged to hunt. The mitigation is real
(the corpus report flags the provisions, and the
certificate path refuses the same shape), and the
per-case record still overstates the claim to anyone
who reads the record alone.

Effect on guarantees: G3.2 names the benchmark100
climb inside its scope. This finding is a second
basis for the G3.2 downgrade in Section 4.

#### M3. The assurance snapshot is stale, and the assurance run fails on this tree

Location: assurance/results/manifest.json, last
regenerated at commit 31452f5. assurance/run.py.

The manifest hashes the source inputs of the evidence
suite. The committed manifest predates the programme's
changes. It holds no entries for files Prompts 2 to 6
added, among them semantica/bundle.py,
semantica/dependencies.py, semantica/review.py, and
semantica/sensitivity.py. Its hashes for
semantica/kernel.py, semantica/sir.py,
semantica/smt.py, and tools/lean_bridge.py differ
from the files in this tree.

Minimal reproducing case: python -m assurance.run in
the audit environment. The run stops with "Snapshot
drift: assurance/results/manifest.json". The CI
assurance job runs the same command, python -m
assurance.run --output, with no failure tolerance, so
the job fails on current main for the same reason.

The measured outputs that completed before the stop
match the committed snapshot byte for byte:
summary.json, provisions.json, and candidates.jsonl.
The numbers stand. The reproduction route the README
publishes, regenerate and compare byte for byte with
this checkout, fails on this checkout.

Why this is major: a published verification route is
broken on the current tree, and the broken artifact
is a generated file the programme left stale across
five prompts.

### Minor findings

#### m1. An enum ordering comparison escapes the kernel as an exception

audit/attacks.py, attack K5. A comparison of an enum
label with an ordering operator, built through
Expr.from_json, makes check_equivalence raise
SIRerror instead of returning UNSUPPORTED. The SMT
backend raises the same error. Callers of the JSON
route receive an exception where the verdict contract
promises a state. No verdict is falsified.

#### m2. An invalid date constant crashes the SMT backend

audit/attacks.py, attack K6. A date-shaped constant
that names no real date, for example "2026-13-45",
makes the SMT backend raise ValueError from
datetime.date.fromisoformat. The kernel decides the
same pair by lexicographic order and returns REFUTED.
On the certificate path, _decide calls the SMT
backend after a REFUTED kernel result when the SMT
backend is selected, so this input crashes
certificate issuance instead of issuing the REFUTED
result. No verdict is falsified.

#### m3. FV-14 stands open, and the audit reproduced its shape

docs/FALSE_VERIFICATION_REGISTER.md, entry FV-14.
Two UNSUPPORTED results from the same _decide
procedure carry inconsistent world counts. The
backend-disagreement path returns the enumeration
counts (2 checked, 2 admissible on a two-world
domain). The undeclared-variable path returns 0 and
0. No verdict depends on the counts. The register
describes the item accurately, and the item remains
unresolved.

#### m4. The cvc5 proof artifact is checked by no code in this tree

semantica/proofcheck.py states that when carcara is
on PATH, tools/check_proof.py runs it. No file named
tools/check_proof.py exists in this tree, and carcara
is absent from this environment.
docs/FALSE_VERIFICATION_REGISTER.md repeats the
reference. The large-domain VERIFIED path pins the
proof's SHA-256. The pin detects a swapped artifact.
Nothing in the tree checks the artifact itself. The
certificate's own reason text states this limit
plainly, so the certificate does not overclaim. The
two document references to a missing tool overstate
the machinery that exists.

#### m5. docs/KNOWN_LIMITATIONS.md carries stale entries

The header dates the document at commit f5065dd, and
later prompts appended current items, so the document
presents itself as maintained. Four entries describe
an older tree:

- "Exact rational terms sit outside the model."
  Prompt 2 moved the model to exact rationals. G2.4a
  records the wider scope.
- "The README count of 335 matches collection." The
  suite now collects 1,911.
- The environment section reports a suite result of
  334 passed and 1 skipped of 335. That result
  belongs to the f5065dd tree.
- The repository state section says the LawLib
  package layout lives on a parallel branch and this
  tree keeps the modules at the top level. PR #1
  merged, and this tree holds lean/LawLib/LawLib/.

Each stale entry understates or misdescribes the
current tree. No guarantee entry rests on them.

#### m6. Two register texts disagree with the tree

- G5.3, unresolved dependencies: "Prompt 5 has not
  run." Prompt 5 ran, and the same entry's supporting
  evidence records its run. The status is unaffected.
- G3.3, unresolved dependencies: "Certificates carry
  no validity window." Certificates carry an attested
  validity window field inside the integrity hash,
  format-checked at verification. The window is
  attested metadata. The register sentence describes
  the pre-field state.

### Observations

#### O1. docs/TRUST_BOUNDARY.md dates itself to the Prompt 2 branch

The header says the document reflects the Prompt 2
branch. Four prompts landed after it. The audit
checked the inventory against the code in Section 5
and found the content largely accurate. The header
understates the document's own currency.

#### O2. Witness bytes vary between runs; verdicts and counts stand

Regenerating benchmark100/CLIMB.md and the
generalization results changed only witness
rendering: dictionary key order, and in two climb
cases which valid distinguishing world the search
returned first. Every verdict, count, and flagged
list matched. G4.2 already records the key-order half
of this as an unresolved dependency. The
witness-choice half extends it. A reader comparing
bytes will see drift where no result changed.

#### O3. The split freeze pins a file the gate protocol rewrites

generalization/splits_manifest.json freezes the
SHA-256 of benchmark_adversarial/results.json. Every
recorded gate run rewrites that file with the run's
commit. The recorded correction at 8f38d78 repaired
the first break. The next committed gate record
breaks the freeze again in the same way. The freeze
design carries the seed of its own next failure.

#### O4. The SSVB total rests on checked-in totals

ssvb/report/totals.json is internally consistent with
the published 900 of 1,000. The case-level submissions
and the referee's per-case output are absent from the
tree. The referee code, ssvb/verify.py, sits in the
tree. The total cannot be recomputed from primary
artifacts in the tree.

#### O5. G1.2 stands under the programme's scoping of FV-17

FV-17 records false verifications in the AI plus Lean
benchmark arm of the SCLB pilot. G1.2 claims no
demonstrated false verification remains unresolved
anywhere in Semantica. The two records agree only
under the programme's scoping: an arm's false
verification is a benchmark finding about the arm,
and a Semantica false verification is a wrong verdict
from Semantica's own paths. The audit found no wrong
verdict from Semantica's own paths, so G1.2 stands.
A reader should know the claim depends on that
scoping, and FV-17 keeps the arm findings visible.

#### O6. The SMT backend declines some pairs the kernel verifies, on gapped domains

On a domain with gaps in its declared values, the
SMT backend reasons over the bounding interval and
declines pairs whose only distinguishing worlds sit
in the gaps. The certificate path then returns
UNSUPPORTED for a pair the kernel alone verifies.
The direction is conservative: a refusal, never a
false verification. semantica/smt.py records the
design in its own comments.

## Section 4. Guarantee audit

One entry per guarantee. A status never rises during
an audit. One downgrade is applied.

- G1.1, INDEPENDENTLY_TESTED. Stands. The Nat
  subtraction case reproduces on both bridge entry
  points, and attack B4 adds a fresh shifted variant
  that also receives REFUTED.
- G1.2, PARTIALLY_ESTABLISHED. Stands. The corpus
  and the gate reproduce at 1,305 of 1,305. FV-20
  stays unresolved by design and concerns a benchmark
  model; no Semantica verdict rests on it. FV-14
  stays open; finding m3 reproduces its shape and it
  changes no verdict. Observation O5 records the
  FV-17 scoping the claim depends on.
- G2.1, INDEPENDENTLY_TESTED. Stands. The typed path,
  the certificate verifier, and the tamper battery
  reproduce. Attacks L1 to L5 and B1 to B5 found no
  opening.
- G2.2, UNESTABLISHED. Stands, verified against the
  tree. Attack B1: a module importing a sibling file
  receives LEAN-REJECTS, no verdict. Attack B2: the
  LawLib submodule import spelling also receives
  LEAN-REJECTS. The LawLib special case itself works
  through the suite tests. The refusal the register
  describes is the behaviour the audit observed.
- G2.3, PARTIALLY_ESTABLISHED. Stands. The CLI path
  produces no Lean proof, as the entry states.
- G2.4a, PROVED. Stands. The model file compiles.
  The axiom audit names only the three approved
  axioms for all seven theorems.
- G2.4b, PARTIALLY_ESTABLISHED. Stands. The
  differential campaigns reproduce. No machine-checked
  link joins the Python code to the model, as the
  entry states.
- G3.1, INDEPENDENTLY_TESTED. Stands. Certificate
  verification re-derives the verdict, and attacks
  C1a to C1f fail to move it.
- G3.2, INDEPENDENTLY_TESTED. Downgraded to
  PARTIALLY_ESTABLISHED by this audit. Two findings
  fall inside the entry's stated scope. Finding M1:
  the bundle dependency guard accepts a whitespace
  target text as a carried target, and the flagship
  s.320.14 bundle upgrades from INSUFFICIENT to
  SUPPORTED at whole-provision scope. Finding M2: on
  the benchmark100 climb, inside this entry's scope,
  per-case verified claims on unresolved-dependency
  provisions carry no scope limit. The priority.py
  marker guard and the certificate path behave as the
  entry describes. The bundle and climb surfaces fall
  short of the tested standard the status names.
- G3.3, PARTIALLY_ESTABLISHED. Stands. Bundles carry
  dates and authority windows. Certificates carry an
  attested window field and no derived window.
  Finding m6 records the register text correction
  this needs.
- G4.1, INDEPENDENTLY_TESTED. Stands. All six verdict
  states appear across semantica/ and the suite
  exercises each.
- G4.2, INDEPENDENTLY_TESTED. Stands. The SCLB
  runner regenerates its report with no byte change,
  the attack accounting test passes in the suite, and
  CI carries the drift checks the entry cites.
  Finding M3 concerns the assurance suite, outside
  this entry's stated scope.
- G4.3, PARTIALLY_ESTABLISHED. Stands. Abstention and
  implementation failure stay folded into the verdict
  vocabulary as the entry states.
- G5.1, INDEPENDENTLY_TESTED. Stands. The
  generalization report labels every number with its
  split, denominator, and evidence class, and the
  audit reproduced those numbers.
- G5.2, PARTIALLY_ESTABLISHED. Stands. The seal and
  the administration machinery reproduce in Section
  6. No reviewer has been recruited, as the entry
  states.
- G5.3, UNESTABLISHED. Stands, verified. Validation
  stands at 0 of 20 and holdout at 0 of 60, the
  review store holds no records, and the scoring
  harness reports every metric not measurable.
  Finding m6 records one stale sentence in the
  entry's text.
- G6.1, INDEPENDENTLY_TESTED. Stands. The
  certificates regenerate byte for byte, and the
  suite pins the premise rankings.
- G6.2, INDEPENDENTLY_TESTED. Stands, inside its
  declared-domain scope, which the entry states.
- G6.3, INDEPENDENTLY_TESTED. Stands. The conflict
  rule has no worked instance, as the entry states.
- G6.4, INDEPENDENTLY_TESTED. Stands. Both worked
  graphs carry the disagreement finding the entry
  describes.
- G6.5, PARTIALLY_ESTABLISHED. Stands. Two bundles
  carry dates. No worked bundle declares an
  amendment or a versioned dependency, as the entry
  states.

## Section 5. Dependency and trust audit

The audit checked the inventory in
docs/TRUST_BOUNDARY.md against the code.

Named components, verified present as described:

- The Lean toolchain, pinned at v4.36.0 through elan.
  Certificates record the version.
- The Lean kernel checker and the axiom gate. The
  gate allows propext, Classical.choice, and
  Quot.sound. The kernel model audit and the bridge
  gate both enforce it in the suite.
- Proof statement generation, two implementations of
  one specification. The audit confirmed the verifier
  carries its own transcription and serializer and
  imports no bridge code for them. Attack L1 confirms
  the byte-equality check fires. The shared
  specification stays a shared premise, as the
  document states.
- Serialization of SIR as JSON and declarations as
  #print text, with SHA-256 fingerprints. Present as
  described.
- The grounding rules, shared by the bridge and the
  verifier. Present as described. A grounding error
  is a shared premise of both, as the document
  states.
- The Python kernel and the SIR evaluator, with the
  Lean model beside them and no machine-checked link.
  Present as described. G2.4b records the same.

Discrepancies and unnamed trust:

- Finding m4: the cvc5 proof artifact. The trust
  document names the SMT backend as a checked
  proposer. The proof artifact behind a large-domain
  VERIFIED rests on cvc5's answer plus a pinned hash.
  No code in the tree checks the artifact. The
  document does not name this gap; the certificate
  reason text and docs/SCOPE.md do.
- The assurance snapshot. assurance/results/ is a
  generated artifact checked into the tree, and the
  README presents it as current evidence. Finding M3
  records that it is stale. The trust document does
  not name checked-in generated artifacts as a class.
  The SCLB, generalization, sensitivity, and climb
  artifacts all regenerated clean during this audit.
  The assurance artifact is the one that did not.
- The review machinery assumes recorded reviewer
  data is honest. The store derives states from
  records and checks their internal consistency. It
  cannot check that a recorded reviewer exists or
  that a formalization is truly independent. G5.2
  states this limit in its trust assumptions. The
  audit found the machinery enforcing every rule it
  states, in attacks P1a to P1d.
- Single point of failure, by design and named: the
  shared grounding code. A grounding defect reaches
  the bridge, the verifier, and the kernel path at
  once. The adversarial corpus guards the demonstrated
  classes. The residual risk stands as the document
  describes it.

## Section 6. Reproducibility and seal audit

Certificates:

- Both stored Lean certificates verify from this
  clean environment through the standalone verifier,
  with no programme state. Section 2, item 6.
- A genuine kernel certificate verifies, and six
  tampered copies fail. Attacks C0 to C1f.
- Sensitivity certificates regenerate byte for byte.
  Section 2, item 7.

Holdout seal:

- benchmark_sclb/corpus.py verify_holdout_lock:
  60 entries checked, no problems, intact.
- verify_freeze: no problems, intact.
- selection_record: split sizes 2 control, 18 dev,
  20 validation, 60 holdout, matching registration.
- benchmark_sclb/review_records.json holds empty
  lists for reviewers, assignments, formalizations,
  adjudications, and the audit trail. The empty store
  matches the 0 reviewed cases the harness reports.
- benchmark_sclb/access_log.json holds exactly the
  two Prompt 4 entries. Neither records a bundle
  access.
- The store refuses holdout assignments and holdout
  formalizations. Attacks P1a and P1a2.
- The review hash chain: the recorded store carries
  an empty audit trail, so the chain has no links to
  verify on real data. The suite test that tampers
  with a chain passes. The chain mechanism is tested;
  the chain itself holds no entries yet.

Freeze records:

- The Prompt 5 split manifest correction at 8f38d78
  checks out. The research register records the old
  hash, the new hash, the reason, and Richardson's
  approval. generalization/splits.py --check passes
  at the corrected freeze hash, and every partition
  count matches the correction record.
- The SCLB freeze record and the holdout lock verify
  intact, as recorded above.
- Observation O3 records the design weakness the
  correction exposed.

## Release recommendation

The audit rule: a clean release requires no
unresolved critical findings.

Critical findings: 0. The recommendation is a clean
release under that rule.

Three major findings stand open: M1, the bundle
dependency guard and the whitespace target text; M2,
climb verdicts carrying no scope limit; M3, the
stale assurance snapshot. Each names its reproducing
case in Section 3. A maintainer who treats a major
finding as release-blocking should hold the release
until M1 is fixed. M1 is the only finding that lets a
record state more than its evidence supports, through
machinery the programme built to prevent exactly
that.

One guarantee downgrade is applied with this audit:
G3.2 moves from INDEPENDENTLY_TESTED to
PARTIALLY_ESTABLISHED in docs/guarantees.json. The
audit applied no upgrade to any entry.

The open items from earlier prompts stand as the
audit found them: FV-20 unresolved by design, owned
by the SCLB benchmark programme; FV-14 open as a
maintenance item; G2.2 sibling imports refused and
UNESTABLISHED; G3.3 certificates carrying no derived
validity window; G5.3 UNESTABLISHED with validation
0 of 20 and holdout 0 of 60, waiting on a review
panel no prompt can supply.

## Resolution addendum, 2026-12-13

This addendum records the fix run that followed the
audit. The findings text above stands untouched. Each
major finding is closed below with its fix commit and
its evidence.

### M1, resolved

Fix commit cfe8ab0. The standard now lives in
semantica.dependencies.target_text_defect, and the
bundle validator and the dependency engine both apply
it. A target text carries its target only when it
holds real content (at least two words and at least
eight non-whitespace characters), is not a placeholder,
and, where the bundle carries a section whose id is
the dependency target, equals that section's text
exactly. A declaration that fails the standard
computes as unresolved. The audit repro
(audit/attacks4.py, cases T1a to T1c) now reports SAFE
on all three: the s.320.14 bundle stays INSUFFICIENT
with supported scope local-condition. Regression tests
in tests/test_dependency_target_text.py cover
whitespace, single character, placeholder, and slight
target texts, a rewritten text for a carried section,
and the genuine worked bundles assessing exactly as
before.

### M2, resolved

Fix commit e874887. The climb pipeline now stamps
every grounded record with a scope. Where the scope
guard fires on the provision text, the record states
local-condition and names the unresolved dependency:
the target reference of a leading priority header
where the text carries one, else the guard marker as
written. Where the guard does not fire, the record
states whole-provision. The generalization study
reran on the fixed pipeline. Dependency honesty for
semantica_full reads 8 of 8, against 0 of 8 in the
Prompt 5 run and in this audit. Every other
semantica_full measure reproduced exactly, and no
verdict changed. The addendum in
docs/GENERALIZATION.md records both numbers.
semantica_alone still reads 1 of 8 on the measure:
that arm reads no source text, so no scope discipline
can attach to its records.

### M3, resolved

Fix commit 37a7199. The assurance snapshot was
regenerated through python -m assurance.run --update.
The change is provenance only: summary.json,
provisions.json, candidates.jsonl, every chart, the
roadmap, and the README assurance block match the
previous snapshot byte for byte, and the result
digests inside the manifest are unchanged. The
manifest now records 99 input files against 88
before, 11 added and 12 hashes updated. A plain
python -m assurance.run now reports Matched 15
artifacts. assurance/README.md records the
regeneration.

### State after the fix run

The full suite in the CI environment reads 1,922
tests: 1,921 passed before the README count update,
the one failure being the count itself, and the sync
tests pass after it. The Prompt 1 adversarial gate
reports GATE: PASS on the fixed tree. The audit
attack harnesses reran: attacks4 reports 12 SAFE and
no findings; attacks2 and attacks3 report no
findings; attacks reports findings only at K5 and
K6, the audit's minor findings m1 and m2, which this
fix run did not take up. G3.2 is re-assessed in
docs/guarantees.json on the M1 and M2 evidence.
