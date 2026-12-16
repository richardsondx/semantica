import LawLib.Reasoning.Frame
namespace LawLib.Deontic.KD
abbrev Query := Frame.Query
def valid (q : Query) :=
  q.frame.valid && q.frame.serial && q.frame.worlds.contains q.here
def obligatory (q : Query) := q.frame.box q.here q.event
def permitted (q : Query) := q.frame.diamond q.here q.event
def forbidden (q : Query) := !permitted q
def violated (q : Query) := obligatory q && !q.event q.here
def check (q : Query) := valid q && obligatory q
def holds (q : Query) := valid q = true ∧ ∀ v ∈ q.frame.next q.here, q.event v = true
theorem correct (q : Query) : holds q ↔ check q = true := by
  simp [check, holds, obligatory, Frame.box_iff]

theorem duty_permits (q : Query) (h : check q = true) : permitted q = true := by
  obtain ⟨ok, all⟩ := (correct q).mpr h
  simp [valid, Frame.serial, List.all_eq_true] at ok
  have ne := ok.1.2 q.here ok.2
  apply (Frame.diamond_iff ..).mpr
  obtain ⟨v, hv⟩ := List.exists_mem_of_ne_nil _ ne
  exact ⟨v, hv, all v hv⟩
end LawLib.Deontic.KD
