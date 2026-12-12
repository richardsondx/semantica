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

/-- `percent amount pct` is `pct` percent of `amount` cents. Same
computation as `percentOfCents`; the short name is the one statute
files use. -/
def percent (amount : Cents) (pct : Percent) : Cents :=
  percentOfCents amount pct

/-- The amount of `amount` cents that falls inside a tax bracket
from `lower` cents up to `upper` cents: nothing below the lower
edge, nothing above the upper edge, the overlap between them. -/
def bracketAmount (amount lower upper : Cents) : Cents :=
  min (max (amount - lower) 0) (upper - lower)

theorem bracketAmount_inside : bracketAmount 500000 200000 400000 = 200000 := by
  decide

theorem bracketAmount_below : bracketAmount 100000 200000 400000 = 0 := by
  decide
