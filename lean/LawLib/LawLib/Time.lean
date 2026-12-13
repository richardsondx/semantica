/-
LawLib.Time: shared time and age predicates for statute files.

These are plain definitions over `Nat`. A statute file imports the
predicate it needs instead of restating the comparison, so a
threshold means the same thing in every file that uses it.

No imports beyond Init. No `sorry`.
-/

/-- `AtLeastAge age threshold` is the proposition that a person
whose age in whole years is `age` has reached `threshold` years.
"At least 18 years of age" is `AtLeastAge age 18`, which includes
age 18 itself. -/
abbrev AtLeastAge (age threshold : Nat) : Prop :=
  age ≥ threshold

/-- `WithinDays gap limit` is the proposition that a gap of `gap`
days is at most `limit` days. A bare "within N days" in a statute
is this predicate. A negated "not within N days" is its negation,
which is a gap of at least N days. -/
abbrev WithinDays (gap limit : Nat) : Prop :=
  gap ≤ limit

/-- `InTaxYearWindow day first last` is the proposition that `day`,
counted from the start of a taxation year, falls on or between
the first and last day of the window, both ends included. -/
def InTaxYearWindow (day first last : Nat) : Prop :=
  first ≤ day ∧ day ≤ last

theorem atLeastAge_boundary : AtLeastAge 18 18 := by
  decide

theorem withinDays_boundary : WithinDays 5 5 := by
  decide

theorem inTaxYearWindow_example : InTaxYearWindow 100 1 365 :=
  ⟨by decide, by decide⟩

/-- A calendar date. The fields are the printed year, month, and
day. This package does not validate the fields against a calendar;
a caller that needs a real calendar date checks the fields. -/
structure Date where
  year : Nat
  month : Nat
  day : Nat
deriving DecidableEq, Repr

/-- A duration counted in whole days. "Within 30 days" and "for a
period of 2 years" both become day counts at the point of use,
where the caller states the conversion it used. -/
abbrev Duration := Nat

/-- A sortable key for a date: year, then month, then day. Two
dates compare by comparing their keys. -/
def Date.key (d : Date) : Nat :=
  d.year * 10000 + d.month * 100 + d.day

/-- `daysWithin elapsed limit` holds when an elapsed day count is
at most the limit. The boundary day counts: an elapsed count equal
to the limit is within it. -/
def daysWithin (elapsed limit : Nat) : Prop :=
  elapsed ≤ limit

/-- Completed years between a birth date and a later date: the
year difference, minus one when the later date has not yet reached
the birth month and day. This is the age a person has on that
date, and the completed-years count for any start and end date. -/
def ageOn (birth on : Date) : Nat :=
  on.year - birth.year -
    (if on.month < birth.month ||
        (on.month == birth.month && on.day < birth.day) then 1 else 0)

/-- Completed years between two dates. Same count as `ageOn`;
the separate name states the caller's intent at the point of use. -/
def yearsCount (start finish : Date) : Nat :=
  ageOn start finish

theorem ageOn_birthday : ageOn ⟨2000, 6, 15⟩ ⟨2018, 6, 15⟩ = 18 := rfl

theorem ageOn_day_before_birthday :
    ageOn ⟨2000, 6, 15⟩ ⟨2018, 6, 14⟩ = 17 := rfl

theorem daysWithin_boundary : daysWithin 30 30 := Nat.le_refl 30
