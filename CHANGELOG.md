# Changelog

## Unreleased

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
