/-
Canada Pension Plan, section 44(1)(a): the retirement pension age.

Source: https://laws-lois.justice.gc.ca/eng/acts/C-8/section-44.html
Read: 2026-12-11 (text as carried in benchmark100/provisions100.json, cpp-s44)

EN: "Subject to this Part, (a) a retirement pension shall be paid to a contributor who has reached sixty years of age;"
FR: (no French text carried in the benchmark entry)
-/

import LawLib

/-- A contributor who has reached sixty years of age. The
"Subject to this Part" header is a priority wrapper over the
whole Part; it is recorded in this file's meta file and in the
header above, and it is not stated here as an ordinary condition,
because the sections it points to are not in this file. -/
def retirementPensionAge (contributor : Bool) (age : Nat) : Prop :=
  contributor = true ∧ AtLeastAge age 60
