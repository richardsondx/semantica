import LawLib.Modal

namespace LawLib.Epistemic
structure Model where
  worlds : List Nat
  agents : List Nat
  access : Nat → Nat → Event

def frame (m : Model) (a : Nat) : Frame := ⟨m.worlds,m.access a⟩
def knows (m : Model) (a : Nat) (p : Event) : Event := fun w => (frame m a).box w p
def announce (m : Model) (p : Event) := {m with worlds := m.worlds.filter p}

structure Query where
  model : Model
  agent : Nat
  here : Nat
  event : Event
  belief : Bool

def valid (q : Query) :=
  q.model.agents.contains q.agent && q.model.worlds.contains q.here &&
  q.model.agents.all fun a =>
    Modal.accepts (if q.belief then .KD45 else .S5) (frame q.model a)

def check (q : Query) := valid q && knows q.model q.agent q.event q.here
def holds (q : Query) := valid q = true ∧
  ∀ w ∈ (frame q.model q.agent).next q.here, q.event w = true
theorem correct (q : Query) : holds q ↔ check q = true := by
  simp [holds, check, knows, Frame.box_iff]

theorem factive (q : Query) (knowledge : q.belief = false) (h : check q = true) :
    q.event q.here = true := by
  obtain ⟨ok,all⟩ := (correct q).mpr h
  simp [valid,knowledge,List.all_eq_true] at ok
  have s := ok.2 q.agent ok.1.1
  simp only [Modal.accepts, Bool.and_eq_true] at s
  exact Modal.T _ _ _ ok.1.2 s.2.1.1 ((Frame.box_iff ..).mpr all)
end LawLib.Epistemic
