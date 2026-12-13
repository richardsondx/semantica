import Mathlib.Algebra.Ring.Parity

namespace MathConsumer.Even

/-- The consumer's own definition, stated with an unbounded
existential. It is outside Semantica's SIR fragment on purpose:
route C (a native Lean proof) is the route for it, and the
workspace bridge must refuse it explicitly on route A. -/
def doubleExists (n : Nat) : Prop := ∃ k : Nat, n = k + k

/-- Route C native semantic proof: the reference interpretation
is Mathlib's `Even`, stated directly in Lean, and it holds of
the actual declaration. -/
theorem doubleExists_iff (n : Nat) :
    Even n ↔ doubleExists n :=
  Iff.intro (fun ⟨k, hk⟩ => ⟨k, hk⟩) (fun ⟨k, hk⟩ => ⟨k, hk⟩)

end MathConsumer.Even
