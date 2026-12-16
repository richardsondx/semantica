namespace LawLib.Causal
/-- The type of each equation restricts it to earlier variables. Context
    is fixed by closing over exogenous inputs when constructing equations. -/
abbrev Equations := (i : Nat) → (Fin i → Bool) → Bool

def value (e : Equations) (i : Nat) : Bool :=
  e i (fun j => value e j.val)
termination_by i
decreasing_by exact j.isLt

def solution (e : Equations) (s : Nat → Bool) :=
  ∀ i, s i = e i (fun j => s j.val)

theorem solves (e : Equations) : solution e (value e) := by
  intro i
  rw [value]

theorem unique (e : Equations) (s : Nat → Bool) (h : solution e s) :
    s = value e := by
  funext i
  induction i using Nat.strongRecOn with
  | ind i ih =>
    rw [h, solves e i]
    exact congrArg (e i) (funext fun j => ih j.val j.isLt)

def intervene (e : Equations) (x : Nat) (b : Bool) : Equations :=
  fun i prev => if i = x then b else e i prev

theorem effective (e : Equations) (x : Nat) (b : Bool) :
    value (intervene e x b) x = b := by
  rw [solves]; simp [intervene]

theorem consistent (e : Equations) (x : Nat) :
    value (intervene e x (value e x)) = value e := by
  symm
  apply unique
  intro i
  by_cases h : i = x
  · simp [intervene,h]
  · simpa [intervene,h] using solves e i

structure Query where
  size : Nat
  equations : Equations
  cause : Nat
  effect : Nat

def valid (q : Query) :=
  decide (q.cause < q.size ∧ q.effect < q.size ∧ q.effect ≠ q.cause)
def alternative (q : Query) :=
  intervene q.equations q.cause (!(value q.equations q.cause))
def check (q : Query) := valid q &&
  (value q.equations q.effect != value (alternative q) q.effect)
def holds (q : Query) := valid q = true ∧
  ∃ s t, solution q.equations s ∧ solution (alternative q) t ∧ s q.effect ≠ t q.effect

theorem correct (q : Query) : holds q ↔ check q = true := by
  simp only [check, Bool.and_eq_true, bne_iff_ne]
  constructor
  · rintro ⟨v,s,t,a,b,h⟩
    rw [unique _ _ a,unique _ _ b] at h
    exact ⟨v,h⟩
  · rintro ⟨v,h⟩
    exact ⟨v,_,_,solves _,solves _,h⟩

def attributed (q : Query) (actions : List (Nat × Nat)) (actor : Nat) :=
  check q && decide ((actor,q.cause) ∈ actions)
end LawLib.Causal
