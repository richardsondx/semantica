namespace LawLib.Probabilistic
/-- Finite sample space with exact integer weights in units of 1/total. -/
structure Space (α : Type) where
  samples : List (α × Nat)
  total : Nat

def mass {α : Type} (p : α → Bool) : List (α × Nat) → Nat
  | [] => 0
  | (x,n)::xs => (if p x then n else 0) + mass p xs

def valid {α : Type} (s : Space α) :=
  decide (s.total > 0 ∧ mass (fun _ => true) s.samples = s.total)

def probability {α : Type} (s : Space α) (p : α → Bool) :=
  if valid s then some (mass p s.samples, s.total) else none

def conditional {α : Type} (s : Space α) (p condition : α → Bool) :=
  let d := mass condition s.samples
  if valid s && d != 0 then some (mass (fun x => p x && condition x) s.samples,d) else none

def independent {α : Type} (s : Space α) (p q : α → Bool) :=
  valid s && mass (fun x => p x && q x) s.samples * s.total ==
    mass p s.samples * mass q s.samples

theorem normalized {α : Type} (s : Space α) (h : valid s = true) :
    probability s (fun _ => true) = some (s.total,s.total) := by
  simp [probability,h,(of_decide_eq_true h : s.total > 0 ∧ _).2]

theorem additive {α : Type} (p q : α → Bool) (xs : List (α × Nat))
    (h : ∀ x, p x = true → q x = false) :
    mass (fun x => p x || q x) xs = mass p xs + mass q xs := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    rcases a with ⟨x,n⟩
    cases hp : p x with
    | true => simp [mass,hp,h x hp,ih,Nat.add_assoc]
    | false => simp [mass,hp,ih]; omega

theorem complement {α : Type} (s : Space α) (p : α → Bool) (h : valid s = true) :
    mass p s.samples + mass (fun x => !p x) s.samples = s.total := by
  rw [← additive _ _ _ (by intro x hx; simp [hx])]
  simpa using (of_decide_eq_true h : s.total > 0 ∧ _).2

structure Query where
  space : Space Nat
  event : Nat → Bool
  numerator : Nat
  denominator : Nat

def check (q : Query) :=
  valid q.space && decide (0 < q.denominator ∧ q.numerator ≤ q.denominator) &&
  decide (q.numerator * q.space.total ≤ mass q.event q.space.samples * q.denominator)

def holds (q : Query) := 0 < q.denominator ∧ q.numerator ≤ q.denominator ∧
  ∃ n d, probability q.space q.event = some (n,d) ∧ q.numerator * d ≤ n * q.denominator
theorem correct (q : Query) : holds q ↔ check q = true := by
  simp only [check, Bool.and_eq_true, decide_eq_true_eq]
  constructor
  · rintro ⟨d,n,a,b,h,t⟩
    unfold probability at h
    split at h
    · rename_i ok
      cases h
      exact ⟨⟨ok,d,n⟩,t⟩
    · contradiction
  · rintro ⟨⟨ok,d,n⟩,t⟩
    exact ⟨d,n,_,_,by simp [probability,ok],t⟩
end LawLib.Probabilistic
