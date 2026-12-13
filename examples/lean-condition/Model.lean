def elector (age : Nat) (citizen on_polling_day : Bool) : Prop :=
  age ≥ 18 ∧ citizen ∧ on_polling_day
