/-
LawLib.Deontic: the three deontic forces Semantica compares.

Force is part of a rule's meaning. A model that turns "must" into
"may" has changed the rule, and Semantica refutes it on force
alone. Statute files use these modes instead of restating them.

No imports beyond Init. No `sorry`.
-/

/-- The force of a rule: what it does to the proposition it
governs. -/
inductive Mode where
  | obligation
  | permission
  | prohibition
  deriving DecidableEq, Repr

/-- `Holds mode p` states what must be true of `p` under a force.
An obligation and a permission both need `p` itself, read in
context: an obligation fails when `p` is false, a permission is
the grant that `p` may hold. A prohibition needs `p` to be false. -/
def Holds : Mode → Prop → Prop
  | .obligation, p => p
  | .permission, p => p
  | .prohibition, p => ¬ p

theorem prohibition_holds_of_false : Holds Mode.prohibition False :=
  fun h => h

theorem obligation_holds : Holds Mode.obligation True :=
  trivial
