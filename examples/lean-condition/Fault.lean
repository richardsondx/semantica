def elector (age : Nat) (citizen on_polling_day : Bool) : Prop :=
  age - 18 ≥ 0 ∧ citizen ∧ on_polling_day

theorem admitsMinor : elector 17 true true := by unfold elector; decide
