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

/-- `Must p`: the rule requires `p`. Same force as
`Holds Mode.obligation`. -/
abbrev Must (p : Prop) : Prop := Holds Mode.obligation p

/-- `May p`: the rule permits `p`. Same force as
`Holds Mode.permission`. -/
abbrev May (p : Prop) : Prop := Holds Mode.permission p

/-- `MustNot p`: the rule forbids `p`. Same force as
`Holds Mode.prohibition`. -/
abbrev MustNot (p : Prop) : Prop := Holds Mode.prohibition p

/-- Hohfeldian claims that are not duties or permissions: a power
changes a legal relation, an immunity blocks a power, an
exemption lifts a duty that would otherwise apply. -/
inductive Claim where
  | power
  | immunity
  | exemption
  deriving DecidableEq, Repr

/-- What a claim states about the proposition it governs. A power
over `p` is the granted ability to bring `p` about. An immunity
against `p` is that `p` cannot be imposed. An exemption from `p`
is that the duty `p` states does not bind. -/
def ClaimHolds : Claim → Prop → Prop
  | .power, p => p
  | .immunity, p => ¬ p
  | .exemption, p => ¬ p

/-- `Power p`: the holder can bring `p` about. -/
abbrev Power (p : Prop) : Prop := ClaimHolds Claim.power p

/-- `Immunity p`: `p` cannot be imposed on the holder. -/
abbrev Immunity (p : Prop) : Prop := ClaimHolds Claim.immunity p

/-- `Exemption p`: the duty `p` states does not bind the holder. -/
abbrev Exemption (p : Prop) : Prop := ClaimHolds Claim.exemption p

theorem mustNot_holds_of_false : MustNot False := fun h => h

theorem immunity_holds_of_false : Immunity False := fun h => h
