namespace Spec

/-- A patient, as this specification models one. Only the weight
band matters to the dosing rule; the adapter below says exactly
what it omits. -/
structure Patient where
  weightKg : Nat
  adult : Bool
  deriving Repr

/-- Custom type: the dose band a patient falls into. -/
inductive DoseBand where
  | low
  | standard
  | high
  deriving DecidableEq, Repr

/-- The actual declaration under verification: low and standard
bands may be dosed under this specification; the high band may
not (it needs a specialist protocol, outside this spec). -/
def bandAllowed (b : DoseBand) : Prop :=
  b = .low ∨ b = .standard

/-- An unrelated wrapper. An adapter about this wrapper must not
certify `bandAllowed`. -/
def wrapperBandAllowed (b : DoseBand) : Prop := bandAllowed b

/-- Route B adapter encoding: 0 = low, 1 = standard, 2 = high.
Preserves only the allowed/blocked classification. -/
def encodeBand (b : DoseBand) : Nat :=
  match b with
  | .low => 0
  | .standard => 1
  | .high => 2

/-- Route B preservation proof, about the ACTUAL declaration. -/
theorem encode_allowed_iff (b : DoseBand) :
    (encodeBand b = 0 ∨ encodeBand b = 1) ↔ bandAllowed b := by
  cases b <;> simp [encodeBand, bandAllowed]

/-- Route C native semantic proof. -/
theorem native_allowed_iff (b : DoseBand) :
    (b = DoseBand.low ∨ b = DoseBand.standard) ↔ bandAllowed b :=
  Iff.rfl

end Spec
