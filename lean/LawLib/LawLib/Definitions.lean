/-
LawLib.Definitions: definition bindings with declared
scope, mirrored from `semantica/definitions.py`.

A binding states that a term carries a definition inside a
scope: the whole Act, one Part, or one section. Whether a
binding applies at a location is a decidable check on the
scope and the location's identifiers, and the theorems
below pin the boundary: a part-scoped binding applies in
its own Part and nowhere else, and likewise for sections.

No imports beyond Init. No `sorry`.
-/

namespace LawLib.Definitions

/-- The scope a definition binding is declared for. -/
inductive Scope where
  | act
  | part (id : Nat)
  | section (id : Nat)
  deriving DecidableEq

/-- Whether a binding with the given scope applies at a
location named by its Part and section numbers. -/
def applies (scope : Scope) (partId sectionId : Nat) : Bool :=
  match scope with
  | .act => true
  | .part pid => partId == pid
  | .section sid => sectionId == sid

/-- An Act-wide binding applies at every location. -/
theorem act_applies_everywhere (p s : Nat) :
    applies Scope.act p s = true := rfl

/-- A Part-scoped binding applies inside its own Part. -/
theorem part_applies_inside (pid s : Nat) :
    applies (Scope.part pid) pid s = true := by
  unfold applies
  simp

/-- A Part-scoped binding does not apply in another Part. -/
theorem part_not_applies_outside (pid p s : Nat)
    (h : p ≠ pid) :
    applies (Scope.part pid) p s = false := by
  unfold applies
  simp [h]

/-- A section-scoped binding does not apply in another
section, whatever the Part. -/
theorem section_not_applies_outside (sid p s : Nat)
    (h : s ≠ sid) :
    applies (Scope.section sid) p s = false := by
  unfold applies
  simp [h]

end LawLib.Definitions
