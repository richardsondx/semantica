def mayEnter (age : Nat) (parent guardian : Bool) : Prop :=
  age ≥ 18 ∨ parent ∨ guardian
