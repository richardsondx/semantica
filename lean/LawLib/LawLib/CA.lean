/-
LawLib.CA: shared Canadian statutory status terms.

Citizenship and permanent residence are facts about a person,
established outside any one statute. They are carried here as
fields of a status record, and the predicates read the fields.
Nothing in this file decides who is a citizen: a statute file
supplies the status, and the predicates only read it. That keeps
the legal question (who holds the status) separate from the
logical question (what follows when they do).

No imports beyond Init. No `sorry`.
-/

/-- A person, identified by a number local to the file that uses
it. The number carries no legal meaning. -/
structure Person where
  id : Nat

/-- The legal status facts a statute may ask about, as boolean
fields. A field is true when the status holds. -/
structure LegalStatus where
  citizen : Bool
  permanentResident : Bool

/-- `Citizen status` holds when the status record says the person
is a Canadian citizen. An abbreviation, so the predicate is the
field test itself and `decide` can evaluate it on a concrete
record. -/
abbrev Citizen (status : LegalStatus) : Prop :=
  status.citizen = true

/-- `PermanentResident status` holds when the status record says
the person is a permanent resident of Canada. -/
abbrev PermanentResident (status : LegalStatus) : Prop :=
  status.permanentResident = true

theorem citizen_example :
    Citizen { citizen := true, permanentResident := false } :=
  rfl

theorem not_citizen_example :
    ¬ Citizen { citizen := false, permanentResident := true } := by
  decide

/-- `OnPollingDay day pollingDay` holds when `day`, counted in
days from any fixed epoch the caller states, is the polling day.
The Canada Elections Act phrases elector qualification with this
condition: the age test runs on polling day, not on the day the
question is asked. -/
def OnPollingDay (day pollingDay : Nat) : Prop :=
  day = pollingDay

theorem onPollingDay_example : OnPollingDay 100 100 := rfl
