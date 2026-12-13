/-
Canada Elections Act, section 3: who is qualified as an elector.

Source: https://laws-lois.justice.gc.ca/eng/acts/e-2.01/section-3.html
Read: 2026-12-11 (text as carried in benchmark100/provisions100.json, cea-s3)

EN: "Every person who is a Canadian citizen and who on polling day is 18 years of age or older is qualified as an elector."
FR: "Tout citoyen canadien qui, le jour du scrutin, a 18 ans ou plus a qualité d'électeur."
-/

import LawLib

/-- Section 3 stated with LawLib: a citizen, on polling day, who
has reached 18 years of age. The age floor includes 18 itself.
The citizenship fact is the LawLib `LegalStatus` record; the
polling-day fact is a boolean, because section 3 asks about one
named day. -/
def electorQualified (status : LegalStatus) (age : Nat)
    (on_polling_day : Bool) : Prop :=
  status.citizen = true ∧ on_polling_day = true ∧ AtLeastAge age 18
