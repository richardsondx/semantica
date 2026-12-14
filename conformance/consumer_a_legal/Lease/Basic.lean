namespace Lease.Basic

/-- Adulthood predicate for tenancy eligibility, in its own module
so the workspace bridge must follow the consumer's import graph. -/
def adult (age : Nat) : Prop := age ≥ 18

end Lease.Basic
