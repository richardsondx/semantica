/-
LawLib.Canons: the two canons of construction used by the
Rizzo demonstration, stated over cause codes.

The canons are the declared rules of `semantica/canons.py`,
whose premises are also stated as rule packs in
`rules/canons/` (expressio-unius.yaml, remedial-liberal.yaml).
A canon here is a named, inspectable premise with a decidable
effect, not a heuristic: applying one is recorded, and
switching the canons off returns the undecided state.

LawLib files compile standalone, with no imports beyond Init,
so this file cannot import `LawLib.Agency`. It works over the
integer codes that `TerminationCause.code` assigns there:
0 employer voluntary, 1 bankruptcy order, 2 employee quit,
3 willful misconduct, 4 frustration. The involuntary losses
are codes [0, 1, 4], the same grouping as
`INVOLUNTARY_LOSSES` in `semantica/agency.py`, which the
Rizzo context builder (`semantica/rizzo.py`) turns into the
protected scope predicate the general canons quantify over.

No imports beyond Init. No `sorry`.
-/

/-- A canon of construction, named so a certificate can record
which canons were applied. -/
inductive Canon where
  | expressioUnius
  | remedialLiberal
  deriving DecidableEq, Repr

/-- The expressio unius effect over cause codes. A reading
whose covered list is `covered` is consistent with an
exclusion list `excluded` when every involuntary cause the
statute did not exclude is covered: an unenumerated
involuntary cause is not silently treated as an exclusion.
Decidable by the instance below (`List.decidableBAll` over
the three involuntary codes), so concrete lists are settled
by `decide`. -/
def ExpressioConsistent (covered excluded : List Nat) : Prop :=
  ∀ c ∈ [0, 1, 4], c ∉ excluded → c ∈ covered

instance (covered excluded : List Nat) :
    Decidable (ExpressioConsistent covered excluded) :=
  inferInstanceAs
    (Decidable (∀ c ∈ ([0, 1, 4] : List Nat),
      c ∉ excluded → c ∈ covered))

/-- The number of involuntary causes a covered list covers. -/
def involuntaryCoveredCount (covered : List Nat) : Nat :=
  ([0, 1, 4].filter (fun c => c ∈ covered)).length

/-- The remedial liberal effect: when a statute is remedial,
a reading that covers at least as many involuntary losses is
preferred over one that covers fewer. This is the selection
rule stated in `semantica/canons.py`. -/
abbrev RemedialPreferred (covered other : List Nat) : Prop :=
  involuntaryCoveredCount other ≤ involuntaryCoveredCount covered

/-- The Rizzo exclusion list [2, 3, 4] (quit, misconduct,
frustration) leaves the bankruptcy order, code 1, unexcluded,
so a reading covering [0, 1] is expressio-consistent with it. -/
theorem expressio_rizzo_consistent :
    ExpressioConsistent [0, 1] [2, 3, 4] := by
  decide

/-- A reading covering only code 0 is not expressio-consistent
with the same exclusion list: the witness is code 1, the
bankruptcy order, which is involuntary, unexcluded, and
uncovered. -/
theorem expressio_rizzo_inconsistent :
    ¬ ExpressioConsistent [0] [2, 3, 4] := fun h => by
  have hmem : (1 : Nat) ∈ [0] := h 1 (by decide) (by decide)
  exact (by decide : ¬ ((1 : Nat) ∈ ([0] : List Nat))) hmem

/-- Under the remedial canon, the reading covering [0, 1] is
preferred over the reading covering only [0]: it covers the
bankruptcy order as well as the voluntary termination. -/
theorem remedial_rizzo_preferred :
    RemedialPreferred [0, 1] [0] := by
  decide
