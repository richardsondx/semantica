import LawLib.Reasoning
open LawLib

def dead : Frame := ⟨[0],fun _ _ => false⟩
example : Modal.accepts .K dead && !(Modal.accepts .T dead) := by decide
example : dead.box 0 (fun _ => false) = true := by decide
def forward : Frame := ⟨[0,1],fun x y => decide (x ≤ y)⟩
example : Modal.accepts .S4 forward && !Modal.accepts .S5 forward := by decide
-- 5 fails: world 0 can reach itself, but successor 1 cannot reach 0.
example : forward.diamond 0 (· == 0) && !forward.box 0 (fun v =>
    forward.diamond v (· == 0)) := by decide
example : Modal.accepts .K ⟨[0,0],fun _ _ => true⟩ = false := by decide

open Epistemic
def agents : Model := ⟨[0,1],[0,1],fun a x y => a == 0 || x == y⟩
def rain : Event := (· == 0)
example : check ⟨agents,1,0,rain,false⟩ := by decide
example : check ⟨agents,0,0,rain,false⟩ = false := by decide
example : check ⟨agents,1,0,knows agents 0 rain,false⟩ = false := by decide
example : check ⟨announce agents rain,0,0,rain,false⟩ := by decide
example : valid ⟨agents,2,0,rain,true⟩ = false := by decide
def mistaken : Model := ⟨[0,1],[0],fun _ _ v => v == 0⟩
example : check ⟨mistaken,0,1,rain,true⟩ && !rain 1 := by decide
example : valid ⟨mistaken,0,1,rain,false⟩ = false := by decide

-- Rain drives both wet ground and umbrella use. Changing the umbrella
-- does not change the ground, even though they coincide observationally.
def weather (wet : Bool) : Causal.Equations
  | 0, _ => wet
  | _+1, prev => prev ⟨0, Nat.zero_lt_succ _⟩
def umbrella : Causal.Query := ⟨3,weather true,1,2⟩
def overdetermined : Causal.Equations
  | 0, _ => true
  | 1, _ => true
  | n+2, prev => prev ⟨0,by omega⟩ || prev ⟨1,by omega⟩
example : Causal.check umbrella = false := by decide +kernel
example : Causal.check {umbrella with cause := 0} = true := by decide +kernel
example : Causal.attributed {umbrella with cause := 0} [(7,0)] 8 = false := by decide +kernel
example : Causal.check ⟨3,overdetermined,1,2⟩ = false := by decide +kernel
example : Causal.valid {umbrella with size := 2} = false := by decide +kernel
open Counterfactual
def noUmbrella : Ranked := ⟨[0,1],id,(· == 1),(· == 1)⟩
example : Closest.check noUmbrella = some true := by decide +kernel
example : Structural.check ⟨umbrella,false,false⟩ = false := by decide +kernel
example : Closest.check {noUmbrella with condition := fun _ => false} = none := by decide +kernel
example : Closest.check {noUmbrella with condition := fun _ => true,rank := fun _ => 1}
    = some false := by decide +kernel

-- The actual weather and resulting duty stay fixed under a public announcement.
def carry : Deontic.KD.Query := ⟨⟨[0,1], fun _ v => v == 0⟩,0,rain⟩
example : Deontic.KD.check carry && !knows agents 0 rain 0 &&
    knows (announce agents rain) 0 rain 0 && !Causal.check umbrella := by decide +kernel
example : Causal.attributed {umbrella with cause := 0} [(7,0)] 7 := by decide +kernel
example : Structural.check ⟨{umbrella with size := 1},true,true⟩ = false := by decide
example : Closest.check {noUmbrella with worlds := [0,0]} = none := by decide
example : knows (announce agents rain) 0 rain 0 &&
    !knows agents 0 rain 0 && Causal.value (weather true) 2 := by decide +kernel
