/-
LawLib.Defeasible: prioritized decision lists over Bool guards.

This mirrors Semantica's `Expr.decide`. A rule with exceptions or
a declared priority ("subject to", "notwithstanding", a general
rule and a special rule) is a list of (guard, outcome) pairs plus
a default. The first pair whose guard is true decides. The order
of the list is part of the meaning: swapping two pairs whose
guards can both hold changes the rule.

No imports beyond Init. No `sorry`.
-/

/-- Evaluate a decision list. Each pair is a guard and the outcome
it selects. The first true guard wins. If no guard is true, the
default decides. -/
def decideList : List (Bool × Bool) → Bool → Bool
  | [], default => default
  | (guard, outcome) :: rest, default =>
      if guard then outcome else decideList rest default

theorem decideList_first_match_wins :
    decideList [(true, false), (true, true)] true = false :=
  rfl

theorem decideList_default_when_no_guard_holds :
    decideList [(false, true), (false, true)] false = false :=
  rfl

theorem decideList_skips_false_guards :
    decideList [(false, false), (true, true)] false = true :=
  rfl
