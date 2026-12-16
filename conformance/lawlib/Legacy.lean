import LawLib

example (p : Prop) : Must p ↔ May p := Iff.rfl
example : ¬ Must False := id
