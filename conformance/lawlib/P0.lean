import LawLib.Reasoning
open LawLib LawLib.Deontic LawLib.Composition

def ideal : KD.Query := ⟨⟨[0,1], fun _ v => v == 1⟩,0,(· == 1)⟩
def choice : KD.Query := {ideal with frame := ⟨[0,1],fun _ _ => true⟩}
example : KD.check ideal && KD.violated ideal := by decide
example : KD.permitted choice && !KD.obligatory choice := by decide
example : KD.valid {ideal with frame := ⟨[0],fun _ _ => false⟩} = false := by decide
example : KD.valid {ideal with here := 2} = false := by decide
example : KD.forbidden {ideal with event := (· == 0)} := by decide

-- Chisholm: go and tell, stay and remain silent, stay and tell.
def go : Event := (· == 0)
def tell : Event := (· != 1)
def visit : Ranked := ⟨[0,1,2],id,fun _ => true,go⟩
example : Best.check visit = some true := by decide
example : Best.check {visit with condition := go, outcome := tell} = some true := by decide
example : Best.triggered {visit with condition := go, outcome := tell} 1 = none := by decide
example : Best.triggered {visit with condition := (· != 0), outcome := fun w => !tell w} 1
    = some true := by decide
-- Forrester structure: avoid damage, but minimize damage if it occurs.
example : Best.check {visit with condition := (· != 0), outcome := (· == 1)}
    = some true := by decide
example : Best.check {visit with condition := fun _ => false} = none := by decide
example : Best.check {visit with rank := fun _ => 0} = some false := by decide
open Best
def power : Position := ⟨0,1,2,.power⟩
def shield : Position := ⟨1,0,2,.immunity⟩
example : exercise [power] 0 1 2 = [⟨1,0,2,.duty⟩,power] := by decide
example : exercise [shield,power] 0 1 2 = [shield,power] := by decide
example : granted [] 0 1 2 = false := by decide
example : granted [⟨0,1,2,.liberty⟩] 0 1 2 = true := by decide
example : KD.check {ideal with event := fun w => granted [⟨w,0,2,.liberty⟩] 1 0 2}
    = true := by decide

open Defeasible
example : resolve (report true false) = .opposed := by decide
example : resolve (report true true) = .supported := by decide
example : resolve (report true true [(2,1)]) = .conflict := by decide
example : resolve (report true true [(1,2),(2,1)]) = .invalid := by decide
example : resolve (report false false [(1,4)]) = .invalid := by decide
example : reaches [(1,2),(2,3)] 2 1 3 := by decide
example : resolve ⟨[],[⟨1,.defeater,[],⟨0,true⟩⟩],[],⟨0,true⟩⟩ = .unknown := by decide
example : resolve ⟨[⟨0,true⟩,⟨0,false⟩],[],[],⟨0,true⟩⟩ = .invalid := by decide
example : resolve ⟨[⟨0,true⟩],[⟨0,.strict,[⟨0,true⟩],⟨1,true⟩⟩],[],⟨1,true⟩⟩ =
    .supported := by decide

open Temporal
example : observe ⟨report false false,29,none,none⟩ = (.supported,some .active,none) := by decide
example : observe ⟨report false false,30,some 30,none⟩ = (.supported,some .fulfilled,none) := by decide
example : observe ⟨report false false,31,none,none⟩ =
    (.supported,some .breached,some .active) := by decide
example : observe ⟨report true true,34,none,some 34⟩ =
    (.supported,some .breached,some .fulfilled) := by decide
example : phase ⟨0,40,31,29,some 30,true⟩ = .breached := by decide
example : phase ⟨0,20,31,30,none,false⟩ = .expired := by decide
example : phase ⟨0,20,31,30,none,true⟩ = .breached := by decide
example : phase ⟨3,2,31,30,none,true⟩ = .invalid := by decide
example : continuous [true,false,true] 3 = false := by decide
example : untilStrong [true,false] [false,true] := by decide
example : next [true] = false := by decide
example : grantDecision false false [] = .unknown := by decide
example : grantDecision true true [] = .conflict := by decide
example : grantDecision true true [(2,1)] = .supported := by decide
example : grantDecision true true [(1,2)] = .opposed := by decide
example : Ranked.valid {visit with worlds := [1,1]} = false := by decide
example : explain (report true true) = (.supported,[3],[1,2]) := by decide
example : (atDay (report true true) [⟨3,5,10⟩] 5).map resolve = some .supported := by decide
example : (atDay (report true true) [⟨3,5,10⟩] 10).map resolve = some .opposed := by decide
example : (atDay (report true true) [⟨3,5,5⟩] 5).isNone := by decide
-- A prohibition as strict fact outweighs a default.
example : explain ⟨[⟨1,false⟩],[⟨7,.defaultRule,[],⟨1,true⟩⟩],[],⟨1,true⟩⟩ =
    (.opposed,[],[7]) := by decide
-- Payment as alternative performance avoids breach, whereas a remedy presupposes it.
example : phase ⟨0,36,31,30,some 30,true⟩ = .fulfilled ∧
    phase ⟨0,36,31,30,none,true⟩ = .breached := by decide

-- Out-of-order rules with large gaps still form a short dependency chain.
def sparse : Defeasible.Query := ⟨[], [
    ⟨3,.defaultRule,[⟨500000,true⟩],⟨1000000,true⟩⟩,
    ⟨2,.defaultRule,[⟨10,true⟩],⟨500000,true⟩⟩,
    ⟨1,.defaultRule,[],⟨10,true⟩⟩],[],⟨1000000,true⟩⟩
example : resolve sparse = .supported := by decide
example : resolve {sparse with rules := sparse.rules.reverse} = .supported := by decide
example : resolve {sparse with rules := sparse.rules.take 2} = .unknown := by decide
