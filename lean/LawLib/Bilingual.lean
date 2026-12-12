/-
LawLib.Bilingual: the shared meaning of two language
versions, mirrored from `bilingual_shared_meaning` in
`semantica/canons.py`.

A version is a predicate over codes. The shared meaning is
the conjunction: a code is in the shared meaning exactly
when both versions cover it. A divergence is a code the
versions separate; its existence is decidable over any
finite code list, and the example below is proved by
`decide`.

No imports beyond Init. No `sorry`.
-/

namespace LawLib.Bilingual

/-- The shared meaning of two versions. -/
def shared (en fr : Nat → Bool) (code : Nat) : Bool :=
  en code && fr code

/-- The shared meaning never exceeds either version. -/
theorem shared_le_left (en fr : Nat → Bool) (code : Nat) :
    shared en fr code = true → en code = true := by
  intro h
  unfold shared at h
  cases he : en code <;> cases hf : fr code <;> simp_all

theorem shared_le_right (en fr : Nat → Bool) (code : Nat) :
    shared en fr code = true → fr code = true := by
  intro h
  unfold shared at h
  cases he : en code <;> cases hf : fr code <;> simp_all

/-- A divergence witness over a finite code list: some code
the two versions separate. -/
def divergent (en fr : Nat → Bool) : List Nat → Bool
  | [] => false
  | c :: rest => (en c != fr c) || divergent en fr rest

/-- The worked pattern: the English version covers code 18
("at least 18"), the French version starts at 19 ("over
18"). Over codes 0 to 30 the versions diverge, and the
shared meaning at 18 is false while at 19 it is true. -/
def enVersion (code : Nat) : Bool := 18 ≤ code
def frVersion (code : Nat) : Bool := 19 ≤ code

theorem versions_diverge :
    divergent enVersion frVersion (List.range 31) = true := by
  decide

theorem shared_at_18 : shared enVersion frVersion 18 = false := by
  decide

theorem shared_at_19 : shared enVersion frVersion 19 = true := by
  decide

end LawLib.Bilingual
