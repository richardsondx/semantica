import LawLib.Reasoning.Frame
namespace LawLib.Modal

inductive System where
  | K | T | S4 | S5 | KD45
  deriving Repr, DecidableEq

def reflexive (f : Frame) := f.worlds.all fun w => f.edge w w
def transitive (f : Frame) := f.worlds.all fun w =>
  (f.next w).all fun v => (f.next v).all (f.edge w)
def euclidean (f : Frame) := f.worlds.all fun w =>
  (f.next w).all fun v => (f.next w).all (f.edge v)

def accepts (s : System) (f : Frame) := f.valid && match s with
  | .K => true
  | .T => reflexive f
  | .S4 => reflexive f && transitive f
  | .S5 => reflexive f && transitive f && euclidean f
  | .KD45 => f.serial && transitive f && euclidean f

structure Query extends Frame.Query where
  system : System

def valid (q : Query) := accepts q.system q.frame && q.frame.worlds.contains q.here
def check (q : Query) := valid q && q.frame.box q.here q.event
def holds (q : Query) := valid q = true ∧ ∀ v ∈ q.frame.worlds,
  q.frame.edge q.here v = true → q.event v = true
theorem correct (q : Query) : holds q ↔ check q = true := by
  simp [holds, check, Frame.box_iff, Frame.next]

theorem distribution (f : Frame) (w : Nat) (p q : Event)
    (imp : f.box w (fun v => !p v || q v) = true) (h : f.box w p = true) :
    f.box w q = true := by
  apply (Frame.box_iff ..).mpr
  intro v hv
  simpa [(Frame.box_iff ..).mp h v hv] using (Frame.box_iff ..).mp imp v hv

theorem T (f : Frame) (w : Nat) (p : Event) (hw : w ∈ f.worlds)
    (r : reflexive f = true) (h : f.box w p = true) : p w = true :=
  (Frame.box_iff ..).mp h w (List.mem_filter.mpr ⟨hw,List.all_eq_true.mp r w hw⟩)

theorem four (f : Frame) (w : Nat) (p : Event) (hw : w ∈ f.worlds)
    (tr : transitive f = true) (h : f.box w p = true) :
    f.box w (fun v => f.box v p) = true := by
  simp only [transitive, List.all_eq_true] at tr
  simp only [Frame.box_iff] at *
  intro v hv u hu
  exact h u (List.mem_filter.mpr ⟨(List.mem_filter.mp hu).1,tr w hw v hv u hu⟩)
end LawLib.Modal
