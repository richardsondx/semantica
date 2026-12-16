import LawLib.Reasoning.Frame
import LawLib.Causal
namespace LawLib.Counterfactual

namespace Closest
abbrev Query := Ranked
abbrev holds := Ranked.holds
abbrev check := Ranked.check
theorem correct (q : Query) : holds q ↔ check q = some true := Ranked.correct q

theorem success (q : Query) (h : q.best ≠ []) :
    check {q with outcome := q.condition} = some true := by
  change (if q.best.isEmpty then none else some (q.best.all q.condition)) = _
  have ok : q.best.all q.condition = true :=
    List.all_eq_true.mpr fun _ hw => Ranked.selected q hw
  simp [h,ok]
end Closest

namespace Structural
open Causal
structure Query where
  model : Causal.Query
  setTo : Bool
  expected : Bool

def modified (q : Query) := intervene q.model.equations q.model.cause q.setTo
def check (q : Query) := valid q.model && (value (modified q) q.model.effect == q.expected)
def holds (q : Query) := valid q.model = true ∧
  ∀ s, solution (modified q) s → s q.model.effect = q.expected
theorem correct (q : Query) : holds q ↔ check q = true := by
  simp only [check, Bool.and_eq_true, beq_iff_eq]
  constructor
  · exact fun ⟨v,h⟩ => ⟨v,h _ (solves _)⟩
  · rintro ⟨v,h⟩
    exact ⟨v,fun s hs => by rw [unique _ _ hs,h]⟩
end Structural
end LawLib.Counterfactual
