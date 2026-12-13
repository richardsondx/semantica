# Support matrix

This document states, construct by construct, how the Lean
translation path treats each construct and what evidence backs
the treatment. It reflects the Prompt 2 branch.

Status words have fixed meanings here.

- Proved: a Lean theorem covers the construct in general.
- Independently validated: each produced translation receives
  its own equivalence proof, checked by Lean and rechecked by
  an independent verifier.
- Tested: test evidence covers the construct. No per-case proof
  covers it.
- Trusted: the construct rests on a named component in
  docs/TRUST_BOUNDARY.md.
- Refused: the path returns UNSUPPORTED for the construct.

Rows describe the typed path (evidence version
lean-condition/2) unless a row says otherwise.

| Construct | Status |
| --- | --- |
| Nat subtraction | Independently validated |
| Signed arithmetic | Independently validated |
| Integer division | Refused |
| Rational division | Refused |
| Typeclass-resolved operations | Independently validated |
| Implicit coercions | Proved |
| Local definitions | Independently validated |
| Structure projections | Independently validated |
| Binder identity | Independently validated |
| Dependent constructs | Refused |
| Bounded quantifiers | Independently validated |
| Unbounded quantifiers | Refused |
| Conditional evaluation | Independently validated |
| Decision lists | Independently validated |
| Modality | Independently validated |
| Unless | Independently validated |
| Comparisons | Independently validated |
| Enum labels, dates, string comparisons | Refused on the typed path |
| Definitional equality | Trusted |

## Evidence, construct by construct

- Nat subtraction: the exporter lowers it to max(0, a - b) over
  Int. The typed transcription never emits a saturating
  subtraction for a source subtraction. Each translation proof
  checks the exact declaration. tests/test_nat_subtraction.py
  and examples/lean-condition carry the elector case.
- Signed arithmetic: Int add, subtract, multiply, negate, min,
  and max map to the same operations in the typed language.
  Each translation proof checks the exact declaration.
- Integer division: the typed language has no division
  constructor. The exporter refuses division. A division claim
  is unrepresentable on this path.
- Rational division: the typed language has no division
  constructor. Rational constants are exact. Rational add,
  subtract, and multiply are supported. Division is refused.
- Typeclass-resolved operations: the exporter elaborates
  instance arguments away. The proof checks the elaborated
  form. The declaration fingerprint covers the elaborated form.
- Implicit coercions: coercions are explicit constructors in
  the typed language: coeNZ, coeNQ, coeZQ. The embedding
  theorems TEval_ofTerm and evalP_ofExpr prove the typed
  evaluator agrees with the kernel model evaluator. Each
  translation is also checked.
- Local definitions: the exporter unfolds helper definitions
  into the SIR. Each helper is recorded as a fingerprinted
  dependency. A changed helper changes its fingerprint. The
  verifier then rejects the certificate.
- Structure projections: a projection of a structure parameter
  lowers to a named variable such as p.field. A projection of
  any other term is refused by the exporter.
- Binder identity: generated proofs apply the declaration by
  parameter name. The elaborated declaration fingerprint
  covers binder names and types. The verifier rejects a
  certificate with altered binders. tests/test_lean_certificate.py
  carries the tamper case.
- Dependent constructs: a type that depends on a value has no
  form in the typed language. The exporter refuses it.
- Bounded quantifiers: the exporter expands a Nat quantifier
  guarded by x < N or x ≤ N, with N a literal under 512, into a
  finite conjunction. The recorded SIR shows the expansion.
  The proof covers exactly that expansion.
- Unbounded quantifiers: the exporter raises an error. The
  verdict is UNSUPPORTED.
- Conditional evaluation: the typed language has ite and
  branch with evalP semantics. The generated proof splits on
  each Bool input. Bridge tests cover if-then-else
  declarations.
- Decision lists: a decide expression transcribes to nested
  branch terms. evalP gives branch the kernel's first-match
  semantics.
- Modality: the typed language carries all six modes. The
  kernel model compares force at the top level and inside a
  claim. The model theorems cover the comparison.
- Unless: the typed language carries unless. evalP gives it
  the kernel's semantics: the exception displaces the main
  claim.
- Comparisons: Nat, Int, and Rat comparisons promote both
  sides to one type and compare there. The theorems
  CmpOp.applyN_eq_apply and CmpOp.applyZ_eq_apply prove the
  native comparisons agree with the rational comparison.
- Enum labels, dates, string comparisons: the typed language
  has no label or date values. Transcription raises an error.
  Such declarations keep the textual path from earlier work or
  return UNSUPPORTED.
- Definitional equality: the generated proof unfolds the named
  declaration and closes with simp and omega. The Lean kernel
  checks the proof term. Automation failure returns
  UNSUPPORTED. The trusted part is narrow: unfolding the named
  declaration is the reading of its meaning.
  docs/TRUST_BOUNDARY.md names it.

## The scope rule

A proof on this path is universally quantified over the
declaration's parameters. The result records the scope
`universal-lean-checked`. A declaration that agrees with its
reference through age 150 and differs at age 151 receives
UNSUPPORTED on this path. The universal proof fails. The path
issues no narrower claim in its place.

The kernel path keeps its own scope. Its certificates name the
method: exhaustive enumeration over the declared finite domain,
or SMT with witness replay. The Lean certificate verifier
prints the scope of every certificate it accepts.

## Differential testing

Differential testing between the Python kernel and the Lean
model gives evidence. It gives no proof. The campaigns, seeds,
and sizes are published in
tests/test_python_lean_differential.py and in
docs/SEMANTIC_SOUNDNESS.md.
