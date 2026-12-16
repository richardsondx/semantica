import LawLib.Reasoning
open LawLib Spatial Probabilistic
def tile : Rect := ⟨1,2,⟨0,0⟩,⟨2,2⟩⟩
def shifted (x y : Int) : Rect := ⟨1,2,⟨x,y⟩,⟨x+2,y+2⟩⟩
example : touching tile (shifted 2 0) := by decide
example : touching tile (shifted 2 2) := by decide
example : overlap tile (shifted 1 1) := by decide
example : disjoint tile (shifted 3 0) := by decide
example : boundary tile ⟨1,2⟩ := by decide
example : Spatial.valid {tile with hi := ⟨0,1⟩} = false := by decide
example : compatible tile {tile with crs := 2} = false := by decide
example : compatible tile {tile with scale := 1} = false := by decide
example : Spatial.check ⟨tile,tile⟩ := by decide

def locations : Space Point := ⟨[(⟨1,1⟩,1),(⟨2,1⟩,2),(⟨3,0⟩,1)],4⟩
example : probability locations (member tile) = some (3,4) := by decide
example : probability locations (interior tile) = some (1,4) := by decide
example : probability locations (boundary tile) = some (2,4) := by decide
def coin : Space Nat := ⟨[(0,1),(1,1)],2⟩
example : Probabilistic.check ⟨coin,(· == 1),1,2⟩ := by decide
example : Probabilistic.check ⟨coin,(· == 1),2,3⟩ = false := by decide
example : independent coin (· == 0) (· == 1) = false := by decide
example : independent coin (· == 0) (fun _ => true) := by decide
example : conditional coin (· == 0) (fun _ => false) = none := by decide
example : conditional coin (· == 0) (· == 0) = some (1,1) := by decide
example : probability {coin with total := 3} (· == 1) = none := by decide
example : Probabilistic.check ⟨coin,(· == 0),0,0⟩ = false := by decide
