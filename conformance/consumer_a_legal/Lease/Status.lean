namespace Lease.Status

/-- Custom type: where a tenancy stands. The grace period is the
exception clause: the rent obligation survives the end of the
term for the grace period, and ends only at termination. -/
inductive TenancyStatus where
  | active
  | gracePeriod
  | terminated
  deriving DecidableEq, Repr

/-- The actual declaration under verification: rent stays payable
while the tenancy is active or in its grace period. -/
def rentObligated (s : TenancyStatus) : Prop :=
  s = .active ∨ s = .gracePeriod

/-- An unrelated wrapper. An adapter or proof about this wrapper
must not certify `rentObligated`. -/
def wrapperRentObligated (s : TenancyStatus) : Prop := rentObligated s

/-- Route B adapter encoding: 1 = active, 2 = gracePeriod,
0 = terminated. The encoding preserves only the obligation
classification; it omits dates, amounts, and parties. -/
def encodeStatus (s : TenancyStatus) : Nat :=
  match s with
  | .active => 1
  | .gracePeriod => 2
  | .terminated => 0

/-- Route B preservation proof, about the ACTUAL declaration. -/
theorem encode_obligated_iff (s : TenancyStatus) :
    (encodeStatus s = 1 ∨ encodeStatus s = 2) ↔ rentObligated s := by
  cases s <;> simp [encodeStatus, rentObligated]

/-- Route C native semantic proof: the reference interpretation,
stated directly in Lean, holds of the actual declaration. -/
theorem native_obligated_iff (s : TenancyStatus) :
    (s = TenancyStatus.active ∨ s = TenancyStatus.gracePeriod)
      ↔ rentObligated s :=
  Iff.rfl

end Lease.Status
