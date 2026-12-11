# Changelog

## Unreleased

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
