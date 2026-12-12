# Semantic soundness

This document states what soundness means for each Semantica
path, and what evidence backs each meaning. It reflects commit
f5065ddb8199f2e3713e6c7d0bbec742d58ad72e.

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

1. The extracted expression agrees with the original
   declaration.
2. The original declaration agrees with the grounded
   reference condition on every typed input.

The second proof is universally quantified. It reaches inputs
beyond any finite enumeration. The finite-domain trap from the
earlier design is now closed on this path: a declaration that
agrees with the reference through age 150 and differs at age
151 receives UNSUPPORTED, because the universal proof fails
and no narrower claim was declared. The declaration with an
explicit age < 150 bound receives REFUTED, because it
disagrees inside the declared reading.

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

The case is a permanent regression in
tests/test_nat_subtraction.py and examples/lean-condition.

## What soundness does not cover

- The reference interpretation can be wrong about the source.
  Grounding rules are declared premises. A sound verdict
  establishes agreement with the reference. It leaves the
  reference open to challenge on its spans and rules.
- The Python kernel code carries no formal proof of its own.
  A Lean model of its decision procedure does carry proved
  soundness theorems, inside the integer fragment the model
  states. Register entries G2.4a and G2.4b separate the two
  claims. The link between the model and the Python code
  rests on tests.
- A bounded verdict says nothing outside its domain. Any
  document that quotes a result must quote its scope with it.
- An UNSUPPORTED verdict states that the system could not
  establish the claim. It does not state that the claim is
  false. REFUTED carries that meaning, with a witness.
