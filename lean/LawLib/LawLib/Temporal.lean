namespace LawLib.Temporal
abbrev Trace := List Bool
def next (xs : Trace) := xs[1]?.getD false
def always (xs : Trace) := xs.all id
def eventually (xs : Trace) := xs.any id
def untilStrong : Trace → Trace → Bool
  | a::as, b::bs => b || (a && untilStrong as bs)
  | _, _ => false

structure Query where
  start : Nat
  stop : Nat
  now : Nat
  due : Nat
  filed : Option Nat
  survives : Bool
  deriving Repr

def effective (q : Query) := decide (q.start ≤ q.now ∧ q.now < q.stop)
def continuous (xs : Trace) (n : Nat) := decide (n ≤ xs.length) && always (xs.take n)
theorem sunset (q : Query) (h : q.stop ≤ q.now) : effective q = false := by
  simp [effective, Nat.not_lt.mpr h]

inductive Status where
  | invalid | pending | active | fulfilled | expired | breached
  deriving DecidableEq, Repr

def valid (q : Query) := decide (q.start < q.stop ∧ q.start ≤ q.due)
def cutoff (q : Query) := if q.survives then q.due else min q.due (q.stop - 1)
def onTime (q : Query) := q.filed.any fun t =>
  decide (q.start ≤ t ∧ t ≤ cutoff q ∧ t ≤ q.now)
def phase (q : Query) : Status :=
  if !valid q then .invalid
  else if q.now < q.start then .pending
  else if onTime q then .fulfilled
  else if !q.survives && decide (q.stop ≤ q.due) && decide (q.stop ≤ q.now) then .expired
  else if q.due < q.now then .breached
  else .active

def check (q : Query) := valid q && decide (q.due < q.now) &&
  (q.survives || decide (q.due < q.stop)) && !onTime q
def holds (q : Query) := valid q = true ∧ q.due < q.now ∧
  (q.survives = true ∨ q.due < q.stop) ∧
  ¬ ∃ t, q.filed = some t ∧ q.start ≤ t ∧ t ≤ cutoff q ∧ t ≤ q.now
theorem correct (q : Query) : holds q ↔ check q = true := by
  cases q with
  | mk a b c d f s =>
    cases f <;> simp [check, holds, onTime, and_assoc] <;> omega

theorem phase_breach (q : Query) : phase q = .breached ↔ check q = true := by
  cases s : q.survives <;> cases t : onTime q <;>
    simp [phase,check,s,t,valid] <;> (repeat' split) <;> simp <;> omega

theorem persistent (q : Query) (n : Nat) (h : check q = true) (later : q.now ≤ n) :
    check {q with now := n} = true := by
  have ⟨v,d,s,m⟩ := (correct q).mpr h
  apply (correct _).mp
  refine ⟨v, Nat.lt_of_lt_of_le d later, s, ?_⟩
  rintro ⟨t, f, a, b, _⟩
  have bound : cutoff q ≤ q.due := by unfold cutoff; split <;> omega
  exact m ⟨t,f,a,b, Nat.le_trans (Nat.le_trans b bound) (Nat.le_of_lt d)⟩
end LawLib.Temporal
