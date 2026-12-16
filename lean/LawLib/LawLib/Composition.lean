import LawLib.Reasoning.Defeasible
import LawLib.Temporal

namespace LawLib.Composition
open Defeasible

/-- Rule ids are independent of input order. Guard evaluation happens before defeat. -/
def report (exempt emergency : Bool) (edges : Edges := [(2,1),(3,2)]) : Query :=
  let duty : Literal := ⟨2,true⟩
  let facts := [Literal.mk 0 exempt, Literal.mk 1 emergency]
  ⟨facts, [⟨1,.defaultRule,[],duty⟩, ⟨2,.defaultRule,[⟨0,true⟩],opposite duty⟩,
    ⟨3,.defaultRule,[⟨1,true⟩],duty⟩], edges, duty⟩

structure Observation where
  rules : Query
  day : Nat
  filing : Option Nat
  cure : Option Nat

/-- Keep the primary record even after the secondary duty is discharged. -/
def observe (q : Observation) : Status × Option Temporal.Status × Option Temporal.Status :=
  let status := resolve q.rules
  let primary : Temporal.Query := ⟨0,36,q.day,30,q.filing,true⟩
  let remedy : Temporal.Query := ⟨31,36,q.day,35,q.cure,true⟩
  if status == .supported then
    (status, some (Temporal.phase primary),
      if Temporal.check primary then some (Temporal.phase remedy) else none)
  else (status, none, none)

/-- Half-open windows on named rules. Omitted windows are unrestricted.
    Recompute the induced priority graph after filtering. Freeze the result
    at activation if later repeal should leave an accrued duty untouched. -/
structure Window where
  rule : Nat
  first : Nat
  stop : Nat

def atDay (q : Query) (windows : List Window) (day : Nat) : Option Query :=
  let ids := q.rules.map Rule.id
  let keys := windows.map Window.rule
  if graphOK q && keys.eraseDups.length == keys.length &&
      windows.all (fun w => decide (w.rule ∈ ids ∧ w.first < w.stop)) then
    let activeRules := q.rules.filter fun r => windows.all fun w =>
      decide (r.id ≠ w.rule ∨ (w.first ≤ day ∧ day < w.stop))
    let kept := activeRules.map Rule.id
    let edges := q.priority.filter fun (a,b) => decide (a ∈ kept ∧ b ∈ kept)
    some {q with rules := activeRules, priority := edges}
  else none

/-- Grants are explicit support, never inferred by failure to find a ban.
    An opposed grant only succeeds with an applicable priority path. -/
def grantDecision (ban grant : Bool) (priority : Edges) : Status :=
  let rules : List Rule := [
    ⟨1,.defaultRule,[⟨0,true⟩],⟨2,false⟩⟩,
    ⟨2,.defaultRule,[⟨1,true⟩],⟨2,true⟩⟩]
  resolve ⟨[⟨0,ban⟩,⟨1,grant⟩],rules,priority,⟨2,true⟩⟩
end LawLib.Composition
