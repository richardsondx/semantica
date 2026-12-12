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
