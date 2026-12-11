# Research ledger

## The question

Can an arbitrary intelligence translate natural language into a
proof-carrying semantic representation whose fidelity claims can be
independently verified by a formally sound, deterministic kernel?

## Ledger

- Can Lean alone certify natural-language fidelity? No, without semantic
  premises. Lean checks that a conclusion follows from a statement; it
  does not check that the statement matches its source.
- Can formal equivalence be checked? Yes, within supported models. In
  v0: exhaustive enumeration over a declared finite domain.
- Can semantic errors produce concrete counterexamples? Yes. Boundary
  errors, deleted exceptions, reversed comparisons and changed
  thresholds all yield a distinguishing world (tests 1–4, 12).
- Can bilingual legislation provide additional constraints? Plausibly
  yes; untested. Canadian federal legislation is equally authoritative
  in English and French (see R. v. Daoust, 2004 SCC 6, on shared
  meaning). Two independent language versions are two constraints on
  one formalization. This is the next grounding-rule family to build.
- Can ambiguity be formally represented? Yes, within the model: a set
  of admissible interpretations, with AMBIGUOUS certified by a witness
  world where they disagree.
- Can unrestricted legal meaning be verified unconditionally? Not in
  general; see the limit argument in docs/SCOPE.md.
- Can a useful semantic proof kernel be built? v0 is evidence for a
  narrow fragment. Generalization is unproven.
- Has the proposed instrument been independently validated? Partially.
  An independent audit by Gemini 4 Neon (via OpenRouter, Dec 10, 2026)
  returned FAIL on the first pass with 9 findings, including a forged-
  reference bypass in certificate verification, AMBIGUOUS certificates
  that could not round-trip, and silent misreadings in the G1 grounding
  rule. All code findings were fixed and are guarded by
  `tests/test_judge_findings.py`; the full report is kept at
  docs/judge-report-gemini-4-neon.md. A second Neon pass returned
  PASS WITH FINDINGS (docs/judge-report-gemini-4-neon-pass2.md): the
  pass-1 holes were confirmed fixed, and its remaining findings —
  whole-clause grounding, pinned certificate metadata, Level 5
  duplicate-minting, and CLI challenge/verify defects — were also
  fixed and are guarded by `tests/test_pass2_findings.py`. The
  Canadian law pre-integration pilot (use-cases/lean-canadian-law/)
  then grounded one of five verbatim provisions under a new rule (G3)
  and recorded the other four as UNSUPPORTED, each for a named reason.
  The full suite is 66 tests. The planned benchmark —
  100 real Canadian provisions, independent annotations, mutated
  formalizations, compared against Lean alone, single-AI review and
  multi-AI consensus — has not yet been run. No benchmark result is
  claimed anywhere in this repository.

## Forge falsification campaign

Each experiment maps to a permanent test in `tests/test_kernel.py`:

- Delete a statutory exception → detected (guardian test).
- Reverse an obligation → detected.
- Change a numerical threshold → valid counterexample produced.
- Introduce a hidden assumption (undeclared variable) → UNSUPPORTED.
- Fabricate a citation (altered evidence span) → verification fails.
- Submit contradictory premises → INCONSISTENT, no vacuous success.
- Generate competing interpretations → AMBIGUOUS preserved.
- Replace the LLM / author entirely → identical certificate ID, same
  verdict.
- Submit an adversarial certificate (forged VERIFIED) → rejected, even
  when re-signed, because verification re-runs the kernel.
- Test unseen legislation inside the fragment → generalizes (hours).
- Disable all AI components → certificates verify in a clean
  subprocess with an empty environment.

## Roadmap

1. Bilingual grounding: paired English/French reference interpretations
   and a triangulation check.
2. Deontic SIR extension: obligation, permission, prohibition as
   first-class modality, with preservation checks.
3. Authority and time: precedent constraints, amendment versions,
   effective dates (invariants 11 and 13).
4. SMT-backed equivalence (Z3 / cvc5) behind the same certificate
   protocol, for domains too large to enumerate.
5. Defeasible rules and precedence for exceptions that override.
6. The 100-provision benchmark described above.
7. Formal verification of the kernel in Lean.
8. Steward integration: semantic certificates as a review gate for
   Lean Canadian Law contributions.

## Prior art acknowledged

Catala (legislation as executable rules, with compiler correctness
proofs; interpretation remains human), Attempto Controlled English
(restricted natural language with formal semantics), LegalRuleML
(norms, exceptions, priorities, alternative interpretations), SMT
solvers Z3 and cvc5, and deontic and defeasible logics. Semantica's
claim is narrow: a proof-carrying certificate protocol that combines
source grounding, equivalence, counterexamples and preserved ambiguity
behind one small deterministic kernel.
