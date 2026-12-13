/-
LawLib.Priority: cross-provision priority, mirrored from
`resolve_priority` in `semantica/priority.py`.

A provision and its target are predicates over codes, each
with an applicability guard. "Subject to" resolution: the
target decides wherever its guard holds, the carrying
provision decides otherwise. "Notwithstanding" resolution:
the carrying provision decides wherever its own guard
holds, the target decides otherwise. Both are the Python
module's `Expr.decide` lowering, stated over Bool.

No imports beyond Init. No `sorry`.
-/

namespace LawLib.Priority

/-- "Subject to" resolution. -/
def subjectTo (targetGuard : Nat → Bool) (target self : Nat → Bool)
    (code : Nat) : Bool :=
  if targetGuard code then target code else self code

/-- "Notwithstanding" (or "despite") resolution. -/
def notwithstanding (selfGuard : Nat → Bool) (self target : Nat → Bool)
    (code : Nat) : Bool :=
  if selfGuard code then self code else target code

/-- Where the target's guard holds, a subject-to provision
yields to the target. -/
theorem subjectTo_yields (targetGuard target self : Nat → Bool)
    (code : Nat) (h : targetGuard code = true) :
    subjectTo targetGuard target self code = target code := by
  unfold subjectTo
  rw [h]
  rfl

/-- Where the target's guard fails, a subject-to provision
decides for itself. -/
theorem subjectTo_self (targetGuard target self : Nat → Bool)
    (code : Nat) (h : targetGuard code = false) :
    subjectTo targetGuard target self code = self code := by
  unfold subjectTo
  rw [h]
  rfl

/-- Where its own guard holds, a notwithstanding provision
overrides the target. -/
theorem notwithstanding_overrides (selfGuard self target : Nat → Bool)
    (code : Nat) (h : selfGuard code = true) :
    notwithstanding selfGuard self target code = self code := by
  unfold notwithstanding
  rw [h]
  rfl

/-- Where its own guard fails, the target decides. -/
theorem notwithstanding_target (selfGuard self target : Nat → Bool)
    (code : Nat) (h : selfGuard code = false) :
    notwithstanding selfGuard self target code = target code := by
  unfold notwithstanding
  rw [h]
  rfl

end LawLib.Priority
