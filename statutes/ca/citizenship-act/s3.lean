/-
Citizenship Act, section 3(1)(a): citizenship by birth in Canada
after the 1977 threshold date.

Source: https://laws-lois.justice.gc.ca/eng/acts/C-29/section-3.html
Read: 2026-12-11 (text as carried in benchmark100/provisions100.json, cit-s3)

EN: "the person was born in Canada after February 14, 1977;"
FR: (no French text carried in the benchmark entry)
-/

import LawLib

/-- Born in Canada, and the birth date is after February 14,
1977. Dates compare by their LawLib date keys. A birth on
February 14, 1977 itself does not pass: the text says after. -/
def citizenByBirth (born_in_canada : Bool) (birth : Date) : Prop :=
  born_in_canada = true ∧ Date.key ⟨1977, 2, 14⟩ < Date.key birth
