namespace Consumer.Residency

/-- A project-specific inductive type. Semantica's SIR has no
representation for it; routes B and C exist for exactly this case. -/
inductive ResidencyStatus where
  | resident
  | nonResident
  | deemedResident
  deriving DecidableEq, Repr

/-- The actual consumer declaration under verification. -/
def isResident (s : ResidencyStatus) : Prop :=
  s = .resident ∨ s = .deemedResident

/-- An unrelated wrapper around the actual declaration. A proof or
adapter about this wrapper must not certify `isResident`. -/
def wrapperIsResident (s : ResidencyStatus) : Prop := isResident s

/-- Route B adapter encoding: the semantic representation of a
ResidencyStatus is a Nat code (0 = nonResident, 1 = resident,
2 = deemedResident). The encoding omits everything except the
classification itself. -/
def encodeResidency (s : ResidencyStatus) : Nat :=
  match s with
  | .resident => 1
  | .nonResident => 0
  | .deemedResident => 2

/-- Route B preservation proof, about the ACTUAL declaration:
the encoded code marks residency exactly when `isResident` holds. -/
theorem encode_resident_iff (s : ResidencyStatus) :
    (encodeResidency s = 1 ∨ encodeResidency s = 2) ↔ isResident s := by
  cases s <;> simp [encodeResidency, isResident]

/-- Route C native semantic proof: the reference interpretation,
stated directly in Lean, holds of the actual declaration. -/
theorem native_resident_iff (s : ResidencyStatus) :
    (s = ResidencyStatus.resident ∨ s = ResidencyStatus.deemedResident)
      ↔ isResident s :=
  Iff.rfl

/-- A theorem that proves `True`. It must never certify anything. -/
theorem proves_true : True := trivial

/-- A theorem about an unrelated proposition. -/
theorem unrelated_theorem (s : ResidencyStatus) :
    encodeResidency s = encodeResidency s := rfl

/-- A sorry-based "proof" of the native statement. The statement is
the right one; the proof must still be rejected at the axiom gate. -/
theorem sorry_resident_iff (s : ResidencyStatus) :
    (s = ResidencyStatus.resident ∨ s = ResidencyStatus.deemedResident)
      ↔ isResident s := by
  sorry

end Consumer.Residency
