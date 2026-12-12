-- Native Lean is the oracle. The exporter receives the four named declarations,
-- never this executable's answers.
def diff (x y k : Nat) : Prop := x - y ≥ k
def nested (x y k : Nat) : Prop := x - (y - k) > y
def shifted (x y k : Nat) : Prop := (x - y) + k ≤ y
def signed (x y k : Int) : Prop := x - y < k

def main : IO Unit := do
  for x in [:64] do
    for y in [:64] do
      let mut row := ""
      for k in [:64] do
        let i : Int := (x : Int) - 32
        let j : Int := (y : Int) - 32
        let l : Int := (k : Int) - 32
        let a := if @decide (diff x y k) (by unfold diff; infer_instance) then 1 else 0
        let b := if @decide (nested x y k) (by unfold nested; infer_instance) then 2 else 0
        let c := if @decide (shifted x y k) (by unfold shifted; infer_instance) then 4 else 0
        let d := if @decide (signed i j l) (by unfold signed; infer_instance) then 8 else 0
        row := row.push ("0123456789abcdef".toList[a+b+c+d]!)
      IO.println row
