/-
LawLib.Money: shared money and percent definitions.

Money is counted in whole cents as an `Int`, so $3,000 is the
number 300000 here and never 3000. Writing the unit into the type
name keeps the cents and dollars readings apart at the point of
use, which is where the classic unit error happens.

No imports beyond Init. No `sorry`.
-/

/-- An amount of money in whole cents. Negative values are
allowed so debts and offsets can be stated. An abbreviation, not
a new type, so amounts use the ordinary `Int` operations and
numerals directly. -/
abbrev Cents : Type := Int

/-- A percentage rate as a whole number of percent: 55 means
55 percent. Fractional rates are stated by the caller in a finer
unit, for example tenths of a percent, and documented there. -/
abbrev Percent : Type := Nat

/-- `percentOfCents amount pct` is `pct` percent of `amount`
cents, computed as `amount * pct / 100`.

The division is integer division. For the non-negative amounts
and rates statutes use, it truncates toward zero, so the result
can be at most one cent below the exact rational value. A statute
file that needs a rounding rule states it on top of this
definition. The definition never rounds up on its own. -/
def percentOfCents (amount : Cents) (pct : Percent) : Cents :=
  amount * (pct : Int) / 100

theorem percentOfCents_example : percentOfCents 10000 55 = 5500 := by
  decide

theorem percentOfCents_zero : percentOfCents 10000 0 = 0 := by
  decide
