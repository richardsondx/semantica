import LawLib.Reasoning.Frame

namespace LawLib.Deontic.Best
abbrev Query := Ranked
abbrev check := Ranked.check
abbrev holds := Ranked.holds
theorem correct (q : Query) : holds q ↔ check q = some true := Ranked.correct q

/-- A norm in the premise position does not establish an actual fact. -/
def triggered (q : Query) (actual : Nat) :=
  if q.worlds.contains actual && q.condition actual then check q else none

inductive Relation where
  | duty | liberty | power | immunity | claim | noRight | liability | disability
  deriving DecidableEq, Repr
def dual : Relation → Relation
  | .duty => .claim | .claim => .duty | .liberty => .noRight | .noRight => .liberty
  | .power => .liability | .liability => .power
  | .immunity => .disability | .disability => .immunity

theorem reciprocal (r : Relation) : dual (dual r) = r := by cases r <;> rfl

structure Position where
  holder : Nat
  other : Nat
  action : Nat
  kind : Relation
  deriving DecidableEq, Repr

def correlative (p : Position) := Position.mk p.other p.holder p.action (dual p.kind)

def exercise (state : List Position) (actor subject act : Nat) :=
  if (⟨actor, subject, act, .power⟩ : Position) ∈ state ∧
      (⟨subject, actor, act, .immunity⟩ : Position) ∉ state then
    (⟨subject, actor, act, .duty⟩ : Position) :: state
  else state

theorem protectedParty (s : List Position) (a b x : Nat)
    (h : (⟨b,a,x,.immunity⟩ : Position) ∈ s) : exercise s a b x = s := by
  simp [exercise,h]

/-- Explicit grants are records. Silence and absence of a ban do not add records. -/
def granted (grants : List Position) (a b x : Nat) :=
  decide ((⟨a,b,x,.liberty⟩ : Position) ∈ grants)
end LawLib.Deontic.Best
