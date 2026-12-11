# Changelog

## Unreleased

- Third audit round: Level 5 provenance is re-grounded at issuance
  and verification (dummy strings and whitespace variants mint
  nothing); the SMT backend bypasses enumeration above 10,000
  worlds with the reliance stated in the certificate; certificates
  carry attested validity_window and source_uri fields; SIR gains
  prioritized decision lists (Expr.decide); the kernel's decision
  procedure is modelled and proved in Lean 4
  (lean/SemanticaKernel.lean); CI installs Lean and runs the full
  suite including the bridge and kernel model tests.

- Second audit round: Level 5 now requires independent provenance
  (a competing interpretation with a source text of its own, the
  EN/FR pair being the canonical case); bare formulas, including
  integer reformulations and domain-vacuous conjuncts, mint
  nothing. Certificate re-parse comparisons are associativity
  insensitive.
- Deontic SIR: first-class modal operators (must, may, must_not).
  Grounding records a source's modality, certificates pin it, and
  the kernel compares deontic force as structure: a permission or
  bare model of an obligation source is REFUTED on force.
- Defeasible SIR: an unless operator with priority by nesting.
- Temporal validity: check_equivalence_at restricts a check to a
  declared date window.
- Integrated SMT backend: semantica/smt.py plus
  `semantica check --backend smt`; verification re-runs the
  exhaustive kernel and requires the same state. Optional
  dependencies declared as extras ([smt], [dev]); CI installs the
  dev extras and runs the SMT cross-check.
- French remainder audit keeps accented letters; Lean comment
  lines no longer truncate multi-line definition bodies.
- External audit response round (docs/criticisms/AUDIT-RESPONSE.md):
  the partial-age rules (G3, G4) refuse negative, disqualifying,
  conditional and permissive force and spelled-out numbers; non-age
  conditions are carried as declared opaque predicates instead of
  prose notes, so truncated models are REFUTED; G2 refuses
  pre-exception conditions and trailing clauses; Level 5 compares
  competing interpretations in canonical normal form, so pure
  rewrites mint nothing.
- Grounding rule G3FR-ans-ou-plus: one French shape under the same
  guards. The Elections Act pair grounds independently in both
  languages to the identical reference.
- Parser accepts flipped comparators (18 ≤ age), as real Lean code
  writes them.
- tools/lean_bridge.py: real Lean 4 type-check plus semantic check
  of one named definition. tools/smt_crosscheck.py: Z3 cross-check
  of the kernel, zero disagreements on 93 pairs.
- Property fuzzing with hypothesis; Bommarito's published traps as
  tests. Test suite is now 162 tests.
- Grounding rule G3-age-or-older for the real statutory pattern
  "N years of age or older", with declared partial scope in the
  certificate's interpretation notes.
- Use cases folder, modelled on lean-lang.org/use-cases: seven cases
  with honest status lines.
- Canadian law pre-integration pilot: five verbatim provisions, one
  grounded with full mutation checks, four refused as UNSUPPORTED for
  named reasons. Runs in the test suite.
- Test suite is now 65 tests.

## 0.1.0, 2026-12-11

First release.

- Deterministic semantic verification kernel over a declared finite
  domain, with six states: VERIFIED, REFUTED, AMBIGUOUS, INSUFFICIENT,
  INCONSISTENT, UNSUPPORTED.
- Proof-carrying certificates. Verification re-grounds the source,
  re-parses the candidate and competing interpretations, pins the
  scope, method and grounding-rule texts, and re-runs the kernel.
- Whole-clause grounding rules: age thresholds (G1a), hours thresholds
  (G1b, G1c), accompaniment exceptions (G2). Anything else returns
  UNSUPPORTED.
- CLI: demo, init, interpret, check, explain, verify, challenge, with
  stable exit codes and JSON output.
- 59 automated tests, including a falsification campaign and the
  regression suites from two independent Gemini 4 Neon audits. The
  first audit result was FAIL, the second PASS WITH FINDINGS. Both
  reports are in docs/, and every code finding from both audits is
  fixed in this release.
- Proof Lab: a generated visual test page with 14 cases, regenerated
  and checked byte-for-byte in CI.
