/-
Citizenship Act, section 5(1)(c)(i): the physical presence count.

Source: https://laws-lois.justice.gc.ca/eng/acts/C-29/section-5.html
Read: 2026-12-11 (text as carried in benchmark100/provisions100.json, cit-s5)

EN: "been physically present in Canada for at least 1,095 days during the five years immediately before the date of his or her application"
FR: (no French text carried in the benchmark entry)
-/

import LawLib

/-- The presence rule stated with its window. `days` is the count
of days physically present in Canada. `within_five_year_window`
is the window condition: those days fell during the five years
immediately before the application date. The window is a named
condition of this definition. A day count with no window is a
different rule, and this file does not state it. -/
def physicalPresence (days : Nat)
    (within_five_year_window : Bool) : Prop :=
  days ≥ 1095 ∧ within_five_year_window = true
