import Lease.Basic

namespace Lease.Rules

/-- A tenant must be an adult. Route A target: the exporter must
unfold the cross-module helper `Lease.Basic.adult`. -/
def eligibleTenant (age : Nat) : Prop := Lease.Basic.adult age

/-- Monthly rent floor for this lease, in dollars. Checked against
a declared SIR interpretation in the conformance script. -/
def rentAtLeast (rent : Nat) : Prop := rent ≥ 1200

/-- Notice deadline: notice is timely only when given at least
30 days ahead. Checked against a declared SIR interpretation. -/
def noticeTimely (days : Nat) : Prop := days ≥ 30

/-- The money calculation itself: total rent over a term. This is
a Nat-valued function, outside the exporter's Prop fragment; the
bridge must refuse it explicitly (the UNSUPPORTED case). -/
def totalRent (months : Nat) : Nat := months * 1200

/-- Maintenance chemical dose ceiling for work in the unit. Its
limit is owned by the science-spec project (Consumer C) and is
depended on cross-project by URN; see the conformance script. -/
def maintenanceDoseOk (dose : Nat) : Prop := 500 ≥ dose

end Lease.Rules
