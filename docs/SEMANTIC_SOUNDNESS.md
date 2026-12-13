# Semantic soundness

This document states what soundness means for each Semantica
path, and what evidence backs each meaning. It reflects the
Prompt 2 branch, steward/prompt2-proof-carrying-translation.

## The rule every path follows

A positive verdict must hold on every admissible input inside
the scope the verdict claims. A counterexample inside that
scope forbids the verdict. A path that cannot establish the
property must return a non-positive verdict. Register guarantee
G1 records this rule and its status.

## The kernel path

The kernel compares a candidate expression with a reference
expression by exhaustive enumeration over a declared finite
domain. VERIFIED on this path means agreement on every world
in that domain that satisfies the declared assumptions.
REFUTED carries a world where the two sides disagree, and
certificate verification re-evaluates both sides at that
world. The claim is bounded by construction. The domain is
part of the certificate, so a reader can see the exact scope.

Soundness on this path rests on the enumeration itself. The
SMT backend cross-checks the same comparisons symbolically.
At f5065dd the cross-check covered 96 pairs with 0
disagreements.

## The Lean bridge path

The bridge makes a stronger claim for supported declarations.
A positive verdict requires two Lean-checked proofs:

1. The declaration agrees with its translation.
2. The translation agrees with the grounded reference
   condition on every typed input.

The second proof is universally quantified. It reaches inputs
beyond any finite enumeration. The finite-domain trap from the
earlier design is now closed on this path: a declaration that
agrees with the reference through age 150 and differs at age
151 receives UNSUPPORTED, because the universal proof fails
and no narrower claim was declared. The declaration with an
explicit age < 150 bound receives REFUTED, because it
disagrees inside the declared reading.

Prompt 2 changed what the translation is. The translation now
targets a typed language inside Lean, lean/SemanticaKernel.lean.
The typed language has Nat, Int, exact rationals, and Bool.
Coercions are explicit terms in the language. The language has
no division and no modulo. Its evaluator, TEval and evalP, is
executable Lean code in the same file as the kernel model. The
embedding theorems TEval_ofTerm and evalP_ofExpr prove the
typed evaluator agrees with the kernel model evaluator on
every expression the kernel model can state.

The first proof now states that the declaration and its typed
form agree on every input. The second proof states that the
typed form and the grounded reference agree on every input.
The result records the scope `universal-lean-checked` and the
evidence version lean-condition/2. A Lean certificate records
the proof script, the axiom report, the declaration
fingerprint, and the dependency fingerprints. An independent
verifier, tools/verify_lean_certificate.py, rechecks the
certificate without the bridge. docs/SUPPORT_MATRIX.md states
the treatment of each construct.

The textual path from earlier work remains as a fallback,
evidence version lean-condition/1. It proves the same universal
claim over the textual SIR. A declaration the typed path
cannot state, such as one using enum labels or dates, uses the
fallback or receives UNSUPPORTED.

Bounded quantifiers hold a narrower position. The exporter
expands a bounded Nat quantifier into a finite conjunction in
the SIR. The recorded SIR shows the expansion. The proofs
cover exactly that expansion. An unbounded quantifier receives
UNSUPPORTED.

## The Nat subtraction lesson

Lean natural subtraction saturates at zero. The faulty elector
declaration, age - 18 >= 0 on Nat, is true at age 17 in Lean.
The earlier pipeline extracted the expression as signed
arithmetic and verified it. The fix has three parts:

- The bridge preserves arithmetic types. Nat subtraction maps
  to max(0, a - b) in signed arithmetic. Int subtraction keeps
  ordinary signed arithmetic.
- Operations with unpreserved semantics are refused. Division
  and modulo on the bridge path return UNSUPPORTED.
- Lean checks the translation itself, as described above.

Prompt 2 added a fourth part. The typed transcription never
emits a saturating subtraction for a source subtraction. A
subtraction in the SIR promotes its operands to Int at least,
because Python subtraction is signed. The saturating Nat
subtraction exists in the typed language with its own stated
semantics. The exporter and the transcription never produce
it for a source subtraction.

The case is a permanent regression in
tests/test_nat_subtraction.py and examples/lean-condition.

## The Python kernel and its Lean model

The Lean model of the kernel now covers the full SIR surface
the kernel decides: exact rational terms, generalized
comparisons, decision lists, unless, and all six modality
modes. Deontic force is compared at the top level and inside a
claim. The model renders nested force as a skeleton: the
multiset of modal subterms, with conjunction and disjunction
order normalized. The theorems verified_sound, refuted_valid,
and inconsistent_iff cover the procedure with the skeleton
check included. refuted_valid now names three witness cases:
top-level force differs, skeleton differs, or content differs
at the witness world.

Differential testing compares the Python kernel with the model.
Two campaigns run in tests/test_python_lean_differential.py:

- Evaluation: seed 20261213. 240 generated expressions, each
  evaluated by Python and by the typed Lean evaluator on 8
  worlds. 1920 checks. All agree.
- Verdicts: seed 20261214. 160 reference and candidate pairs
  decided by the Python kernel and by the model over the same
  48 worlds, plus one deterministic inconsistency check. All
  agree.

The verdict campaign found a real gap before it passed. Its
first run disagreed on 14 pairs. Every disagreement was a modal
mode flipped inside a larger expression. The Python kernel
refused each pair on nested force. The model, before the fix,
compared only top-level force and verified each pair. The
skeleton check in the model closes the gap. The campaign sizes
and seeds stay published so the result can be reproduced.

Differential testing gives evidence. It gives no proof. The
model theorems are proofs about the model. No machine-checked
proof links the Python code to the model.

## What soundness does not cover

- The reference interpretation can be wrong about the source.
  Grounding rules are declared premises. A sound verdict
  establishes agreement with the reference. It leaves the
  reference open to challenge on its spans and rules.
- The Python kernel code carries no formal proof of its own.
  A Lean model of its decision procedure does carry proved
  soundness theorems, over the fragment the model states. The
  model now states the rational fragment and nested deontic
  force. Register entries G2.4a and G2.4b separate the two
  claims. The link between the model and the Python code rests
  on the differential campaigns above.
- A bounded verdict says nothing outside its domain. Any
  document that quotes a result must quote its scope with it.
- An UNSUPPORTED verdict states that the system could not
  establish the claim. It does not state that the claim is
  false. REFUTED carries that meaning, with a witness.
