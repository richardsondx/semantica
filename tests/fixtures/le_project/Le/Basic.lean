namespace Le

structure Patient where
  dose : Nat
  weight : Nat

/-- Written with `≤`: the LE.le orientation. -/
def leVar (dose : Nat) : Prop := dose ≤ 500

/-- The same proposition written with `≥`: the GE.ge orientation. -/
def geVar (dose : Nat) : Prop := 500 ≥ dose

/-- `≤` over a structure projection. -/
def leProj (p : Patient) : Prop := p.dose ≤ 500

/-- `≥` over a structure projection. -/
def geProj (p : Patient) : Prop := 500 ≥ p.dose

/-- Strict `<`: LT.lt has the same projection-function clash. -/
def ltVar (dose : Nat) : Prop := dose < 500

/-- `≤` over Int. -/
def leInt (dose : Int) : Prop := dose ≤ 500

end Le
