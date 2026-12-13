import Mathlib.Data.Nat.Basic

namespace MathConsumer.Basic

/-- A plain threshold predicate in a project that depends on
Mathlib. Route A target: the workspace bridge must resolve it
through the project's real Mathlib dependency environment. -/
def atLeastTwo (n : Nat) : Prop := n ≥ 2

end MathConsumer.Basic
