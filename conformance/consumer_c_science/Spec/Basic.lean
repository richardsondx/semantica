namespace Spec

/-- Dose ceiling for the dosing specification, in milligrams.
This is the definition other projects depend on by URN
(urn:semantica:science-spec:dose-limit@r1); see the published
snapshot under semantic/snapshot. -/
def withinLimit (dose : Nat) : Prop := 500 ≥ dose

/-- A Nat-valued conversion, outside the exporter's Prop
fragment; the bridge must refuse it explicitly (the
UNSUPPORTED case). -/
def doseInGrams (dose : Nat) : Nat := dose / 1000

end Spec
