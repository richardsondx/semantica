# Response to the December 2026 external audit

An external audit of this repository (cloned at 628fdfc) reproduced
live defects against the code and rated the project: certificate
engineering B, true semantic solution D+ / C-. The audit was right
on every reproduced point. This file records what reproduced, what
was fixed, and what remains open. Nothing here is asserted without
a test or a named gap behind it.

## What reproduced, and the fix

1. **G3 and G4 inverted polarity.** "Nobody who is 18 years of age
   or older may apply", "...is disqualified from voting", "...is
   ineligible" all grounded as affirmative age rules. Fixed: the
   partial-age rules now refuse negative and disqualifying force
   (nobody, no one, without, ineligible, disqualified, prohibited,
   barred, forbidden, excluded, denied, fails), permission modality,
   and conditional or exception language. Regression tests:
   tests/test_audit_fixes.py.
2. **Spelled-out numbers bypassed the single-number guard.**
   "...must also have twenty-one years of residency" grounded while
   dropping the residency quantity. Fixed: any spelled-out number
   word in the sentence blocks the partial-age rules.
3. **Partial extraction certified truncated models.** The Elections
   Act model `age ≥ 18`, which omits citizenship and polling day,
   verified with the omission carried in a prose note. Fixed by
   carrying conditions, not notes: every non-age fragment of a
   partial-age sentence must now be inert scaffolding or a declared
   opaque condition from a small printed dictionary. Opaque
   conditions enter the reference as uninterpreted conjuncts. The
   age-only model of Elections Act s. 3 is now REFUTED, with the
   counterexample being an 18-year-old non-citizen. The pilot and
   the benchmark corpus were corrected, with the correction recorded
   in both files.
4. **G2 dropped pre-exception conditions.** "enter without a
   ticket" and "enter if intoxicated" grounded as the plain entry
   rule. Fixed: only an allowlisted venue phrase, or nothing, may
   stand between "enter" and "unless".
5. **G2 turned trailing clauses into accompaniers.** ", except on
   Tuesdays" became a variable named except_on_tuesdays. Fixed:
   commas inside the list are refused (an Oxford comma before "or"
   excepted), items are capped at three words, and items carrying
   relative or negative words (who, not, without, convicted, and
   similar) are refused.
6. **Level 5 vacuity.** The competing expression ¬(age < 18), a
   pure rewrite of the reference, minted a Level 5 certificate.
   Fixed: competing interpretations are compared in a canonical
   normal form (negations pushed inward with comparator flips, De
   Morgan, flattening, sorting). A rewrite of the reference is the
   same reading and mints nothing. A genuinely different formula
   that agrees over the domain (age > 17) still counts.
7. **A test built a certificate that verify rejects.** The
   criticism battery passed an English sentence as a competing
   interpretation's source and never called verify_certificate.
   Fixed: the test passes the competing model text and asserts
   verify_certificate(cert) == (True, []).

## What the same round added

- **Real Lean 4 bridge** (tools/lean_bridge.py): type-checks a real
  .lean file with the real Lean kernel (toolchain version
  recorded), extracts one named definition, and checks its meaning.
  In tests, the mutated model `age > 18` compiles in Lean and is
  REFUTED by Semantica; `18 ≤ age` compiles and VERIFIES (the
  parser now accepts flipped comparators); an arithmetic body is
  reported as outside the fragment, not approximated.
- **French grounding seed** (rule G3FR): the Elections Act pair
  grounds independently in English and French and produces the
  identical reference. Register entry 29 moved from OPEN to
  PARTIAL.
- **SMT cross-check** (tools/smt_crosscheck.py): the exhaustive
  kernel's verdicts were compared against a Z3 encoding on 93
  pairs (benchmark models plus generated pairs), with every
  witness replayed through Expr.evaluate. Zero disagreements. The
  package itself stays dependency-free; Z3 is a check on the
  kernel, not a part of it.
- **Property fuzzing** (tests/test_fuzz.py, hypothesis): kernel
  witness soundness, grounding mutation safety (a mutated sentence
  grounds identically or refuses, never to a different meaning),
  and certificate tamper rejection.
- **Bommarito's traps as tests** (tests/test_bommarito_traps.py):
  the 18 U.S.C. 1030 comparator trio at exactly $5,000, the
  5 U.S.C. 8461 unit error refuted at $3,000, the impossible
  1982/1963 interval as INCONSISTENT, the satisfiable overlapping
  floors with a replayed witness.

## What remains open, honestly

- **No Lean elaboration.** The bridge extracts a definition body
  textually. It does not elaborate Lean terms, and bodies with
  arithmetic, quantifiers or if/then/else are outside the fragment.
  The audit's demand for a real elaborator bridge stands as future
  work.
- **No deontic or defeasible SIR.** Modality is still handled by
  refusal, exceptions by the G2 shape and by assumptions. Priority
  between provisions (canons, authority) is register entries 9 and
  31, still open.
- **No temporal validity.** Register entry 26, still open.
- **The hardest case still declares its reference.** The script now
  says so in its own output (check 0): the regulation's English
  text for that shape returns UNSUPPORTED today. Grounding the
  "not within N days / hours" shape from prose is open work.
- **The 100-provision benchmark has still not been run.** The
  corpus stands at 32 entries plus the 5-provision pilot. Coverage
  of real provisions is 2 of 5 in the pilot (the Elections Act in
  both languages), and no accuracy claim is made beyond measured
  samples.
- **The third Neon audit is still pending** an OpenRouter credit
  top-up, as the README states.

## On the rating

The audit's split rating is accepted as accurate for the code it
cloned. The fixes above raise the floor where the audit found the
holes: no known input in the supported fragment inverts a rule or
drops a condition silently, and every certificate the test suite
builds now passes offline verification. The headline claim of the
project is unchanged and narrower than "a semantic solution for
Lean": Semantica checks, for a small declared fragment, whether a
formal statement says what its source says, and refuses everything
else. The fragment grew by one French shape and one Lean bridge in
this round. It did not grow by adjectives.

## Second audit and response round (same day)

The second audit re-verified every claim of the first response,
confirmed all seven original defects closed, and raised the split
rating to A- (engineering) and C (semantic solution). It found two
remaining edges, both accepted and fixed:

- **Level 5's structural Catch-22.** Any disagreement with a
  competing interpretation yields AMBIGUOUS, so Level 5 could only
  ever be minted by extensionally identical reformulations
  (age > 17, age ≥ 18 ∧ age ≥ 0). Fixed by changing what Level 5
  means: a competing interpretation now counts only when it
  carries independent provenance, a source text of its own that
  differs from the main source. The canonical case is the same
  provision in its other official language, grounded independently
  and agreeing. Bare formulas mint nothing. The certificate
  records each competing interpretation's provenance, and
  verification recomputes the level from it.
- **Minor edges.** A Lean comment line before a definition body no
  longer truncates the body (both the bridge and the model parser
  now strip comments per line), and the French remainder audit
  keeps accented letters instead of splitting words on them.

The same round closed the four items the audit named as the road
to a higher semantic rating, each at an honestly stated scope:

- **Deontic SIR.** Modal operators (must, may, must_not) are
  first-class. Grounding records a source's modality, the kernel
  compares deontic force as structure, certificates pin it. A
  permission or bare model of an obligation source is REFUTED on
  force. Hohfeldian power remains unmodelled and is named as such
  in the register.
- **Defeasible SIR.** An unless operator with priority by nesting
  models exceptions that displace a general rule inside their
  scope, including the lex specialis pattern, checked by the same
  kernel.
- **Temporal validity.** check_equivalence_at restricts a check
  to a declared date window; a formalization faithful inside its
  window and wrong outside is verified inside and refuted outside.
  Certificates still carry no validity window of their own, and
  amendment versioning is not modelled. Register entry 26 is
  PARTIAL, not closed.
- **Integrated SMT solver.** semantica/smt.py is a package backend
  behind `semantica check --backend smt`, with witness replay;
  verification re-runs the exhaustive kernel and requires the same
  state. CI installs the dev extras and runs the cross-check.
- **The 100-provision blind benchmark, run.** benchmark100/: 139
  real federal provisions (100 core plus a 55-provision extension,
  duplicates removed), predictions written from reading and
  committed before the run. Result: 1 grounded, 138 refused, 139
  of 139 predictions correct, zero false accepts, 3 of 3 mutations
  refuted. The coverage number, under 1 percent of sampled
  provisions, is the finding. The fragment is sound where it
  reaches and refuses where it does not; it reaches very little
  real statutory text, and the register and README now say so with
  the measurement attached.

What remains open after this round: Lean elaboration, canons and
authority hierarchy, precedent, a comparative accuracy study
against direct LLM reading, the Neon judge pass 3 (still pending
an OpenRouter credit top-up), and grounding coverage growth, which
is now a measured problem (gate 3 of the Lean Canadian Law
integration plan) rather than a rhetorical one.

## Third audit and response round (same day)

The third audit re-verified the second round in full (including
running benchmark100 live), raised the ratings to A (documentation
and CI discipline), A- (certificate protocol), and C / C+ (general
semantic solution), and named three remaining edges in the new
mechanisms. All three are addressed here, plus the bounded items
from its A+ blueprint for the certificate protocol:

- **Level 5 provenance is now re-grounded.** Verification (and
  issuance) requires each provenance text to ground, under the
  declared rules, to exactly the competing interpretation it
  claims to come from, and compares texts with surrounding
  whitespace normalized. The audit's two forgeries (a dummy
  string; the source plus a trailing space) now mint Level 4 and
  a hand-forged Level 5 fails verification. CLI check gained
  --competing-origin for provenance files.
- **The SMT backend bypasses enumeration at scale.** Above
  10,000 worlds, `check --backend smt` decides through the SMT
  path directly: the non-enumerative guards (declared variables,
  evidence spans) still run, REFUTED rests on a replayed witness,
  and VERIFIED at that scale rests on the solver, which the
  certificate's reasons state. What this round does not do is
  proof-carrying UNSAT: no Alethe/LFSC proof checking is claimed.
- **Temporal and promulgation metadata are in the certificate
  core.** validity_window and source_uri are hash-covered and
  format-checked at verification, labelled attested rather than
  derived.
- **Prioritized decision lists.** The audit was right that
  unless is boolean suspension. SIR now also has Expr.decide:
  (guard, outcome) pairs in priority order with a default, where
  an exception can invert an outcome and order is part of the
  meaning. Colliding rules with no declared precedence remain
  unrepresented; the register says so.
- **The kernel's decision procedure is proved in Lean 4** for the
  propositional core (lean/SemanticaKernel.lean): soundness,
  counterexample validity, and non-vacuity, no sorry. The Python
  code is not thereby verified; the proved object is the
  procedure's design.
- **Lean runs in CI.** ci.yml installs elan (Lean 4.23.0), so the
  bridge tests and the kernel model tests run on every commit;
  the README test counts were updated and the sync test now
  requires the CI count to equal the total.

Not attempted in this round, and not claimed: Lean elaboration
(the bridge still extracts textually), rational and unit types,
compositional grounding beyond the eight rules, Hohfeldian power,
proof-carrying UNSAT, and the head-to-head accuracy study against
direct LLM reading (register entry 14). Those are the general
solution's climb, and the benchmark100 coverage number (1 of 139)
remains the honest measure of how far the grounding layer reaches
today.

## A+ programme, stage 1 and Milestone 1 (same day)

Richardson directed the full climb: five milestones from the
auditor's blueprint, run in order, with the zero-false-accept
discipline preserved.

Stage 1 (shipped): rational constants in SIR and the model parser
(1.5, 3/2, exact via Fraction, JSON round-trip), money units in
models canonicalized to cents at parse time (3000 dollars and
300000 cents are the same claim; 300000 dollars is a different,
refutable one), linear offsets on variables normalized at parse
time (age + 1 ≥ 19 is age ≥ 18; the Lean bridge inherits this),
and spelled-out numbers plus the "has reached N years of age"
form in grounding. benchmark100 coverage moved 1 to 2 of 139
(CPP s. 44(1)(d)(i)(A) now grounds); false accepts remain 0. The
small size of that move is itself the finding: the corpus's
provisions are mostly long multi-condition texts, and
whole-clause shapes cap the gain. Compositional grounding
(Milestone 4) is the real unlock, as the blueprint said.

Milestone 1 (shipped): the Lean kernel model now covers modality
and decision lists (branch chains) with the three theorems
re-proved, no sorry. Large-domain VERIFIED now asks cvc5 for a
proof-carrying second opinion: it must agree the difference
query is unsatisfiable and produce a proof, whose canonical
serialization is SHA-256-pinned in the certificate
(semantica/proofcheck.py); a cvc5 counterexample inside the
declared domain against a Z3 VERIFIED is a soundness alarm and
issues UNSUPPORTED instead. Two honest limits: the pinned
artifact is a canonical serialization of the cvc5 proof tree,
not the Alethe interchange format, and independent proof
checking needs carcara, which is not vendored (the PyPI package
named carcara is an unrelated quantum library; it was checked
and not used).

Next: Milestone 2, the Lean elaboration bridge.

Milestone 2 (shipped): the elaboration bridge. lean/export is a
Lean program that imports a module compiled by the real Lean
toolchain (v4.36.0, driven through a throwaway Lake project by
tools/lean_bridge.check_lean_model_elaborated) and lowers the
elaborated definition body: helper definitions unfolded from the
environment, let bindings substituted, ite case-split, linear
arithmetic over Nat/Int/Rat normalized to var OP const (including
rational literals and coefficient division), structure
projections lowered to named variables (p.age), and bounded Nat
quantifiers (∀ x < N → φ) expanded over their finite range.
Non-linear multiplication, division by a variable, unbounded
quantifiers, and higher-order constructs return UNSUPPORTED with
the construct named. Two engineering notes from the build: the
embedded Lean frontend in this environment would not parse
ordinary notation from an imported Init environment, so the
bridge compiles with the real toolchain and imports the olean
instead of re-elaborating source text in-process; and the
exporter pins its own toolchain (v4.36.0, whose Init carries Rat)
and records the version in every result. The textual bridge
remains for quick checks and keeps its stated limits.

Milestone 3 (shipped): rich legal SIR. Rational constants were
already in from stage 1. Added: unit discipline (a comparison
may carry a canonical unit: cents, days, hours, years, percent,
mg_per_100ml, date; when the variable declares a different unit
the kernel returns UNSUPPORTED with a unit-mismatch reason, on
both the exhaustive and the large-domain SMT paths; money still
canonicalizes to cents at parse time), calendar dates as a
first-class domain type (ISO strings, chronological order, in
both the kernel and the SMT backend with ordinal conversion and
witness translation), Hohfeldian modality (power, immunity,
exemption beside must, may, must_not, compared structurally),
and kernel.detect_conflicts: rule pairs whose guards overlap
with different outcomes are reported with a witness, which is
the unprioritized-conflict finding a decision list then resolves
by declared order. cvc5 proof production declines date domains
by name rather than mistranslating them.

Milestone 4 (shipped): compositional grounding as a second,
opt-in pipeline (semantica/compositional.py, rule C1), on the
untrusted-decomposition discipline: clauses are split, each is
grounded by a declared pattern with its exact span or carried as
a first-class Opaque predicate quoting its words, modality is
read per provision, unless-clauses become defeasible nodes, and
verify_certificate re-grounds compositional certificates through
the same pipeline. The 21 CFR hardest case now grounds its
English paraphrase end to end to exactly the declared premise
(check 0 updated; the strict pipeline still refuses it, and the
script says both). EN and FR Elections Act texts ground
independently to kernel-equivalent references. Measured on
benchmark100: 18 of 139 provisions carry at least one real
grounded condition (13 percent, from 2), 120 are opaque-only,
1 refuses. Two defects were caught by spot-checking the run and
fixed before shipping: "at least N years" grounded durations as
ages (now ages require age words; bare years are a duration
quantity), and an opaque slug named "amount" claiming the money
domain (slugs can no longer claim a quantity domain, and the
amount domain cap dropped from 100M to 1M values after the
collision built a 3.8 GB domain and OOM-killed a run).

Milestone 5 (partial, reported as such): the fuzz expansion ran
(rationals, unit canonicalization, decide priority permutations,
date boundaries, certificate tampering). Two parts did not run.
The French corpus completion is blocked on the same /fra/ fetch
limit recorded in benchmark100 (the official French pages are
not retrievable from this environment; the EN/FR triangulation
that does exist, Elections Act plus the compositional FR shapes,
is tested). The head-to-head accuracy study is designed (100+
statutory fact-pattern and boundary questions; three arms:
direct LLM reading, unverified LLM-to-Lean, Semantica-verified
Lean) but unrun: its LLM arms need an independent model endpoint
and the project's OpenRouter credits are exhausted. Register
entry 14 stays OPEN GAP with the blocker named. Claiming the
study, or the 70 percent coverage target, without running them
would break the discipline the whole programme runs on: the
measured compositional number is 18 of 139 provisions with at
least one real grounded condition, published as measured.
