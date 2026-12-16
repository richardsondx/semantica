namespace LawLib

abbrev Event := Nat → Bool

/-- Worlds outside the carrier are ignored by every modal operator. -/
structure Frame where
  worlds : List Nat
  edge : Nat → Event

namespace Frame
def valid (f : Frame) : Bool :=
  !f.worlds.isEmpty && f.worlds.eraseDups.length == f.worlds.length

def next (f : Frame) (w : Nat) := f.worlds.filter (f.edge w)
def box (f : Frame) (w : Nat) (p : Event) := (f.next w).all p
def diamond (f : Frame) (w : Nat) (p : Event) := (f.next w).any p

theorem box_iff (f : Frame) (w : Nat) (p : Event) :
    f.box w p = true ↔ ∀ v ∈ f.next w, p v = true := List.all_eq_true

theorem diamond_iff (f : Frame) (w : Nat) (p : Event) :
    f.diamond w p = true ↔ ∃ v ∈ f.next w, p v = true := List.any_eq_true

def serial (f : Frame) := f.worlds.all fun w => !(f.next w).isEmpty

structure Query where
  frame : Frame
  here : Nat
  event : Event
end Frame

/-- Undefined when no candidate satisfies the condition. Ties are universal. -/
structure Ranked where
  worlds : List Nat
  rank : Nat → Nat
  condition : Event
  outcome : Event

namespace Ranked
def valid (q : Ranked) :=
  !q.worlds.isEmpty && q.worlds.eraseDups.length == q.worlds.length
def candidates (q : Ranked) := if valid q then q.worlds.filter q.condition else []
def best (q : Ranked) := q.candidates.filter fun w =>
  q.candidates.all fun v => decide (q.rank w ≤ q.rank v)
def check (q : Ranked) : Option Bool :=
  if q.best.isEmpty then none else some (q.best.all q.outcome)
def holds (q : Ranked) := q.best ≠ [] ∧ ∀ w ∈ q.candidates,
  (∀ v ∈ q.candidates, q.rank w ≤ q.rank v) → q.outcome w = true

theorem correct (q : Ranked) : holds q ↔ check q = some true := by
  unfold check
  split
  · rename_i h
    simp [holds, List.isEmpty_iff.mp h]
  · rename_i h
    have ne : q.best ≠ [] := by simpa using h
    simp [holds, ne, List.all_eq_true]
    simp [best, List.all_eq_true]

theorem selected (q : Ranked) {w : Nat} (h : w ∈ q.best) :
    q.condition w = true := by
  have c := (List.mem_filter.mp h).1
  unfold candidates at c
  split at c
  · exact (List.mem_filter.mp c).2
  · simp at c
end Ranked
end LawLib
