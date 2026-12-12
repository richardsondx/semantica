# False Verification Register

This register records every demonstrated false verification in
the Semantica record, historical and new. A false verification
is a positive verdict that a counterexample inside the claimed
scope refutes. Wrong non-positive verdicts and crashes are
recorded here too, marked as their own classes, because each
one shows a place where the system's output diverged from the
semantics it claims. Resolved entries stay in the register.

Statuses use plain words. RESOLVED means a fix landed and a
regression test locks the behaviour. PARTIALLY RESOLVED means
part of the class is closed and part remains open, and the
entry says which part. UNRESOLVED means the behaviour still
occurs and the entry names the work that owns the fix.
RECORDED means the item is a scorer, record, or benchmark
finding rather than a wrong verdict from the kernel.

Entries FV-01 to FV-20 come from the repository record: the
criticism register, the guarantees documents, the known
limitations, the two external judge reports, the changelog,
and the tests that lock the fixes. Entries FV-21 onward come
from the Prompt 1 falsification campaign of December 2026.

## Historical entries

### FV-01. Nat subtraction elector (false VERIFIED)

Source: the Canada Elections Act elector sentence. Candidate:
a Lean model reading `age - 18 ≥ 0` over Nat. Nat subtraction
truncates at zero, so the model admits a 17-year-old, and the
textual bridge once read the subtraction as signed arithmetic
and certified the model. Distinguishing input: age 17, citizen
true, on polling day true. Affected components: the textual
Lean bridge, certificate issuance. Resolution: the bridge now
reads the elaborated definition and refutes the model with
that counterexample. Status: RESOLVED. Locked by
tests/test_nat_subtraction.py and
tests/adversarial/test_lean_bridge.py.

### FV-02. Forged certificate bypassing grounding (false VERIFIED)

A hand-built certificate claimed VERIFIED for a candidate that
the source does not ground. Verification once trusted the
certificate's own fields. Resolution: verify_certificate
re-grounds the reference from the source, re-parses the
candidate from its stated source, and re-runs the decision
procedure. Status: RESOLVED. Locked by
tests/test_judge_findings.py and
tests/adversarial/test_certificate_integrity.py.

### FV-03. Ambiguity skipped (false REFUTED class)

Certificates for genuinely ambiguous sources were rejected, and
the ambiguity check was skipped on one path, so a REFUTED could
issue where AMBIGUOUS was the true state. Resolution: the paths
share one decision procedure, and ambiguity is checked before a
verdict issues. Status: RESOLVED.

### FV-04. Grounding silent misreadings (false VERIFIED class)

The strict grounding path once read partial clauses as whole
rules: a negation dropped, a second threshold dropped, an
exception dropped, a wrong variable bound, modality ignored, an
out-of-range threshold collapsed to a constant. Each misreading
fed a reference the source does not state. Resolution: whole
clause grounding with refusal of partial readings, over two
audit rounds. Status: PARTIALLY RESOLVED at the time of the
Pass 2 report, which closed with PASS WITH FINDINGS. The
refusals are locked by tests/test_pass2_findings.py and
tests/adversarial/test_grounding_regressions.py. The
compositional path carries separate gates for the same classes.

### FV-05. Counterexample, level, and count forgery (integrity)

Verification once accepted certificates whose counterexample,
level, or world counts were rewritten after issuance.
Resolution: verification checks the counterexample in-domain
and against the assumptions, the exact kernel witness, the
counts, and the level. Status: RESOLVED. The Prompt 1 tamper
battery re-tests this class in
tests/adversarial/test_certificate_integrity.py, including a
swapped distinguishing world, which verification rejects
because the certificate must carry the kernel's own witness.

### FV-06. Leading-whitespace span shift (integrity)

Evidence spans shifted by leading whitespace once validated
against the wrong text. Resolution: span validation accounts
for the shift. Status: RESOLVED.

### FV-07. Article mangling in grounding (wrong reference)

A source phrase with an article was read into a wrong variable
name (a_legal_guardian). Resolution: the grounding rules bind
the stated variable. Status: RESOLVED.

### FV-08. Documentation overclaims (record class)

Documents once claimed quantifier support, invariant coverage,
and level guarantees the code does not provide. Resolution:
the claims were rewritten to match the code. Status:
PARTIALLY RESOLVED. Invariant 10, quantifiers, remains an open
gap in the guarantee register.

### FV-09. SCLB invalid-certificate counter (scorer error)

The SCLB scorer never incremented its invalid-certificate
counter, so accepted invalid certificates would have been
under-reported. Resolution: the counter was fixed and an
injection test added in tests/test_integrity.py. Status:
RESOLVED.

### FV-10. Pass 2 blocker bypasses (false VERIFIED class)

The second judge round grounded sources the first round had
fixed, through new surface forms: "No employee shall work more
than 44 hours" read as hours > 44, "cover 18" matched as "over
18", "18.5 years" read as 18, extra sentences ignored, Oxford
comma lists misread. Resolution: whole-clause grounding.
Status: recorded as PARTIALLY FIXED in the Pass 2 report and
treated as fixed by the later whole-clause work. Locked by
tests/test_pass2_findings.py with 11 parametrised sources.

### FV-11. Unpinned certificate metadata (integrity)

Scope and trusted-premise fields of a certificate could be
rewritten after issuance. Resolution: the fields are pinned
into the verified core. Status: RESOLVED. Locked by
tests/test_pass2_findings.py. The Prompt 1 battery re-tests
scope and grounding-rule rewriting in
tests/adversarial/test_certificate_integrity.py.

### FV-12. Level 5 trivial minting (false VERIFIED class)

Duplicate or rewritten competing models once minted level 5
results from vacuous provenance. Resolution over three audit
rounds: a competing reading counts only when its own source
text differs and grounds to exactly it. Status: RESOLVED.

### FV-13. CLI challenge false CHALLENGE VALID (wrong verdict)

The CLI challenge path checked a counterexample without its
domain or assumptions and could declare an invalid challenge
valid. Resolution: the challenge check applies the domain and
the assumptions. Status: RESOLVED. Locked by
tests/test_pass2_findings.py.

### FV-14. UNSUPPORTED world-count accounting (record class)

The _decide procedure's world counts on one UNSUPPORTED path
were inconsistent with the counts on sibling paths. No verdict
depended on the counts. Status: RECORDED. No resolution is
recorded in the repository. The item changes no verdict and
stays open as a maintenance item.

### FV-15. Finite-domain trap on the Lean bridge (scope)

A Lean model that agrees with its source only inside a finite
bound (age ≥ 18 ∧ age ≤ 150) could once draw a positive
reading. Resolution: the bridge declines bounded models of
this shape as UNSUPPORTED. Status: RESOLVED on the bridge
path. Locked by tests/test_nat_subtraction.py and
tests/adversarial/test_lean_bridge.py.

### FV-16. External-audit grounding items (false VERIFIED class)

The external audit found polarity errors, spelled-out numbers
misread, a truncated Elections Act model that certified with
the omission carried in a prose note, pre-exception conditions
dropped, and trailing clauses read as accompaniers. Resolution:
fixes recorded in the changelog and docs/criticisms/
AUDIT-RESPONSE.md. Status: RESOLVED. Locked by
tests/test_audit_fixes.py.

### FV-17. SCLB pilot Lean-arm false verifications (benchmark)

Cases sclb-003, sclb-041, and sclb-061 produced false
verifications in the AI plus Lean benchmark arm. These are
benchmark findings about that arm. The Semantica arm recorded
zero false verifications in the same pilot. Status: RECORDED.
Guarantee register entry 14 stays PARTIAL at n=6.

### FV-18. SCLB scorer strictness on abstention (scorer error)

The scorer scored abstention packaging as failure in cases the
protocol counts as abstention. Resolution: the scorer was
revised. The as-run scores were left unaltered. Status:
RESOLVED.

### FV-19. Test-count wording (record error)

A report stated "335 passed" without the condition that makes
the number exact: the cvc5 proof-pin test runs only when cvc5
is installed. Resolution: the register entry was corrected to
state the condition. Status: RESOLVED. The Prompt 1 campaign
ran with cvc5 installed, and the test ran and passed.

### FV-20. ita-s81 suspected model error (open by design)

A model in the SCLB set is suspected of erroring against its
source. The case was pre-registered and left unresolved by
design, so the benchmark keeps an honest open item. Status:
UNRESOLVED by design. Owner: the SCLB benchmark programme.

## Prompt 1 campaign entries

### FV-21. SMT backend blind to nested deontic force (false VERIFIED)

Source: "A person must be at least 18 years old." Reference:
must(age ≥ 18) ∧ may(citizen). Candidate: must(age ≥ 18) ∧
must_not(citizen). Expected: REFUTED. The contents agree on
every world and the force differs, and force is part of the
claim. Actual at 0b70dd0: the exhaustive kernel returned
REFUTED. The SMT backend returned VERIFIED. Its encoding reads
a modal node as its propositional content and compared root
modality only. Distinguishing input: any admissible world, for
example age 20, citizen true; the force difference is
structural and world-independent. Failed invariant: for every
VERIFIED result, candidate and reference agree on every
admissible input within the claimed scope. Affected components:
semantica/smt.py, the large-domain path in
semantica/certificate.py (_decide with backend "smt"), and
semantica/proofcheck.py. At certificate level the same pair on
a 15,251-world domain drew VERIFIED with a cvc5 UNSAT proof
pin, because the cvc5 encoding shares the blind spot, so the
second solver's agreement was no independent check for this
class. The priority module also calls the SMT backend alone
above 100,000 worlds. Resolution: check_equivalence_smt now
compares modal subterms before trusting its encoding and
refutes with an admissible witness, and unsat_proof declines
pairs whose modal subterms differ. Regression tests:
tests/adversarial/test_backend_agreement.py. Status: RESOLVED.
Commit 2f5a1ce.

### FV-22. SMT witness outside the declared values (false REFUTED)

Domain: variable x with declared values [0, 10]. Reference:
x ≥ 5. Candidate: x ≥ 10. Expected: VERIFIED. At x = 0 both
sides are false and at x = 10 both are true. Actual at
0b70dd0: the kernel returned VERIFIED and the SMT backend
returned REFUTED with witness x = 5. The solver reasons over
the bounding interval, and 5 is in the interval and absent from
the declared values. Distinguishing input: none exists in the
domain; the claimed witness is the defect. Failed invariant: a
REFUTED must rest on a world in the claimed scope. Affected
components: semantica/smt.py witness construction and replay.
Resolution: the backend checks witness membership in the
declared values and returns UNSUPPORTED when the witness falls
outside them. Regression test:
tests/adversarial/test_backend_agreement.py. Status: RESOLVED.
Commit 2f5a1ce.

### FV-23. SMT crash on rational comparisons (crash)

Reference: rate ≥ 1/20. Candidate: rate > 0, over a rational
grid. Expected: a verdict. Actual at 0b70dd0: the SMT encoder
raised KeyError for the variable, because its comparison branch
read the integer variable table for a variable held in the
rational table. A crash issues no verdict, so no false
verification resulted. The defect hid every rational comparison
from the backend. Affected components: semantica/smt.py _to_z3.
Resolution: the comparison branch encodes rational variables
against the real variable, and ordered comparisons on boolean
variables raise the backend's unavailable error, which callers
turn into UNSUPPORTED. Regression test:
tests/adversarial/test_backend_agreement.py. Status: RESOLVED.
Commit 2f5a1ce.

### FV-24. Ambiguity check blind to nested force (wrong verdict class)

check_ambiguity compared root modes only and returned no
finding for two readings that differ only in nested force, the
same difference check_equivalence refutes. Expected: AMBIGUOUS.
Actual at 0b70dd0: no finding. The level 5 provenance route
cannot mint from such a reading pair, because grounding
produces no nested modals. The build_certificate route accepts
extra interpretations re-parsed from JSON SIR sources, and
those can carry nested modals. Affected components:
semantica/kernel.py check_ambiguity. Resolution: the check
compares the modal subterms below each reading's root, the
same comparison check_equivalence makes. The first version of
this fix compared canonical content at the root as well. The
full suite caught the error: readings the certificate path
wraps in the source modality, stated as equivalent rewrites
(age ≥ 18 against age > 17), drew AMBIGUOUS where VERIFIED was
correct, seven failures across the judge, Pass 2, and audit
suites. A false AMBIGUOUS is a wrong verdict of the
non-positive kind. The comparison was narrowed to mirror
check_equivalence, and both the nested-force case and the
equivalent-rewrite cases pass. Regression tests:
tests/adversarial/test_backend_agreement.py and the existing
level 5 suites. Status: RESOLVED. Commits 2f5a1ce and the
narrowing commit that follows it on this branch.

### FV-25. Empty-values domain crash (crash)

A domain variable with an empty values list raised IndexError
from Domain.worlds, and both backends propagated the crash.
Expected: INCONSISTENT, because no world exists. Affected
components: semantica/sir.py Domain.worlds, semantica/smt.py
bounds construction. Resolution: worlds yields nothing when a
value list is empty, both backends return INCONSISTENT, and the
SMT backend guards its bounds computation. Regression tests:
tests/adversarial/test_backend_agreement.py. Status: RESOLVED.
Commit 2f5a1ce.

### FV-26. SMT root-force REFUTED without a witness (evidence defect)

The SMT backend's root-force path returned REFUTED with no
counterexample, where the kernel returns the first admissible
world. The same path outranked the consistency check, so
contradictory assumptions with differing root force drew
REFUTED from the SMT backend where the kernel returns
INCONSISTENT. The verdicts were directionally right and carried
no witness a replay could check. Found by the differential
campaign: 91 of 400 generated pairs (seed 20261212) hit the
missing witness. Affected components: semantica/smt.py.
Resolution: the force check now runs after the consistency
check and attaches an admissible witness inside the declared
values, or declines as UNSUPPORTED. Regression tests:
tests/adversarial/test_backend_agreement.py and
tests/adversarial/test_differential.py. Status: RESOLVED.
Commit c78f9bd.

## Examined in this campaign and found sound

Certificate tamper battery. The battery changed one material
field at a time on a VERIFIED certificate and recomputed the
public hash. Verification rejected every material change:
candidate, reference, domain, assumptions, evidence spans,
result state, grounding rule text, scope text, and the temporal
record. One acceptance deserves a plain statement. A REFUTED
certificate whose candidate is changed to a different refuted
candidate, with the hash recomputed, verifies, because
verification re-derives the verdict and the derived verdict is
still REFUTED. The bundle the holder ends with states a true
verdict about the changed candidate.

Attested certificate fields. validity_window, source_uri, and
created_by ride outside the verdict. The protocol labels the
first two as attested metadata and excludes authorship from the
hashed core by design. The Prompt 1 battery confirms the
implementation matches that design: adding or changing these
fields changes nothing the verdict rests on, because
verification re-derives the verdict from the source. The unsat
proof pin is format-checked at certificate verification time
for the same reason: the verdict is re-derived, so a swapped
pin cannot carry a false verdict. Checking the pin as an
artifact belongs to tools/check_proof.py with carcara.

Lean bridge scope behaviour. A Nat definition that coerces to
Int, `(Int.ofNat age) - 18 ≥ 0`, draws UNSUPPORTED from the
bridge. The definition is equivalent to age ≥ 18, so a positive
verdict would be sound, and the bridge declines it anyway.
Declining costs coverage and risks nothing. The corpus records
the behaviour in tests/adversarial/test_lean_bridge.py so the
scope limit is a stated decision.

Lean let bindings. A probe against a pre-merge tree reported
REFUTED with no counterexample for `let t := 18; age ≥ t`, a
definition equivalent to age ≥ 18. The result does not
reproduce on this tree. Run in-tree at 0b70dd0 with the Prompt
1 fixes, the bridge returns VERIFIED and the certificate
carries the candidate age ≥ 18 under the source's obligation.
The case is in the corpus at
tests/adversarial/test_lean_bridge.py so the shape stays
watched. No register entry was opened: a defect that cannot be
reproduced on the tree under assessment is a report about
another tree, and the register records demonstrated behaviour
on stated commits.

Method text on certificates. The method field names a decision
procedure from a fixed set, and verification re-runs the stated
method. On small domains both methods decide exhaustively in
effect, and the large-domain SMT route is closed by the FV-21
fix. Swapping the method text between the two values changes
no verdict the battery could reach.
