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

/-- `Unless conclusion exception` is a conclusion with an
exception: the conclusion holds and the exception does not. A
statute that states the exception first states the same pair in
the other order; the pair, not the word order, is the meaning. -/
def Unless (conclusion exception : Prop) : Prop :=
  conclusion ∧ ¬ exception

/-- `SubjectTo outcome priority` states an outcome that yields to
a priority condition: the outcome holds when the priority
condition holds (it displaces the general rule) or when the
outcome holds on its own. Used for outcome propositions, where
"subject to section X" means section X decides first. -/
def SubjectTo (outcome priority : Prop) : Prop :=
  priority ∨ outcome

/-- A priority list: (guard, outcome) pairs in the order the
statute gives them, first match first. Same list `decideList`
evaluates. -/
abbrev PriorityList := List (Bool × Bool)

/-- Evaluate a priority list against a default outcome. Same
evaluation as `decideList`; the name states the caller's intent. -/
def priorityDecide (rules : PriorityList) (default : Bool) : Bool :=
  decideList rules default

theorem unless_example : Unless True False := ⟨trivial, fun h => h⟩

theorem priorityDecide_example :
    priorityDecide [(false, false), (true, true)] false = true := rfl
