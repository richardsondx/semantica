/-
LawLib.Authority: the authority hierarchy and precedent
resolution rule of `semantica/authority.py`, stated over
dated precedent records.

A question is closed by precedent only when the highest
tier present in the graph is itself active at the query
date: a lower court's ruling does not settle a question the
higher court has taken up. That is the rule `resolve` in
`semantica/authority.py` implements, and it is why the
Rizzo question stays open in 1996 and closes in 1998.

The two files state the same rule over different date
encodings. Python carries ISO date strings, which sort
lexicographically in chronological order; this file carries
dates as `Nat`s in YYYYMMDD form, whose numeric order is
the same order, so the encodings are order-isomorphic. Tier
ranks agree with the `TIERS` table in `semantica/
authority.py`. The active window is the same: a precedent
is active from its effective date up to, but not
including, the date it is superseded, if any. The closing
rule is the same: a selection is made only when the
graph's top tier is active. Ties at the top tier break by
the latest effective date. Reading codes: 0 is the narrow
reading, 1 the contextual reading, the two readings of
`LawLib.Agency`.

No imports beyond Init. No `sorry`.
-/

/-- A court or tribunal tier. The rank of a tier decides
which of two active precedents governs. -/
inductive CourtTier where
  | adminTribunal
  | trialCourt
  | appellateCourt
  | supremeCourt
  | constitutional
  deriving DecidableEq, Repr

/-- The rank of a tier, as in the `TIERS` table of
`semantica/authority.py`: AdminTribunal 1, TrialCourt 2,
AppellateCourt 3, SupremeCourt 4, Constitutional 5. -/
def CourtTier.rank : CourtTier → Nat
  | .adminTribunal => 1
  | .trialCourt => 2
  | .appellateCourt => 3
  | .supremeCourt => 4
  | .constitutional => 5

/-- One precedent: a ruling by a court at a tier, adopting
a reading of a provision, in force from `effectiveFrom`
until `supersededOn` if it is ever superseded. Dates are
`Nat`s in YYYYMMDD form. `readingCode` names the reading
adopted: 0 is the narrow reading, 1 the contextual
reading. -/
structure Precedent where
  id : Nat
  tier : CourtTier
  effectiveFrom : Nat
  supersededOn : Option Nat
  readingCode : Nat
  deriving DecidableEq, Repr

/-- A precedent is active at a date when the date has
reached its effective date and has not reached the date
it was superseded, if any. The same window as
`PrecedentNode.active_at` in `semantica/authority.py`. -/
def activeAt (p : Precedent) (date : Nat) : Bool :=
  decide (p.effectiveFrom ≤ date) &&
    match p.supersededOn with
    | none => true
    | some s => decide (date < s)

/-- The highest tier rank present in a graph, active or
not. The closing rule is stated against this rank, not
against the best active rank. -/
def topRank (ps : List Precedent) : Nat :=
  ps.foldr (fun p acc => Nat.max p.tier.rank acc) 0

/-- Keep the later of two precedents by effective date;
the tie-break at a shared tier. -/
def pickLatest (acc : Option Precedent) (p : Precedent) :
    Option Precedent :=
  match acc with
  | none => some p
  | some q => if q.effectiveFrom ≤ p.effectiveFrom
              then some p else some q

/-- Resolution of a graph at a date: among the precedents
active at the date whose tier rank is the graph's top
rank, the one with the latest effective date. When no
precedent is active, or none of the active precedents
sits at the top rank, the result is `none`: the question
is not closed. The same rule as `resolve` in
`semantica/authority.py`. -/
def resolve (ps : List Precedent) (date : Nat) :
    Option Precedent :=
  let top := topRank ps
  let cands := (ps.filter (fun p => activeAt p date)).filter
    (fun p => p.tier.rank == top)
  cands.foldl pickLatest none

/-- The closing selection, stated separately: the
resolution result, kept only when the winner sits at the
graph's top rank. Under `resolve` as defined the check is
already implied, but stating it makes the closing rule a
named step a reader can audit, as in `semantica/
authority.py`, where a graph whose top tier is inactive
selects nothing. -/
def resolveClosing (ps : List Precedent) (date : Nat) :
    Option Precedent :=
  match resolve ps date with
  | some w => if w.tier.rank == topRank ps then some w
              else none
  | none => none

/-- The resolution rule as a predicate: `winner` is the
precedent a graph selects at a date when the winner is in
the graph, is active at the date, sits at the graph's top
rank, and no other active precedent outranks it or shares
its rank with a later effective date. Decidable by the
instance below (`List.decidableBAll` over the graph), so
concrete graphs are settled by `decide`. -/
def selects (ps : List Precedent) (date : Nat)
    (winner : Precedent) : Prop :=
  winner ∈ ps ∧
  activeAt winner date = true ∧
  winner.tier.rank = topRank ps ∧
  ∀ p ∈ ps, activeAt p date = true →
    p.tier.rank ≤ winner.tier.rank ∧
    (p.tier.rank = winner.tier.rank →
      p.effectiveFrom ≤ winner.effectiveFrom)

instance (ps : List Precedent) (date : Nat)
    (winner : Precedent) : Decidable (selects ps date winner) :=
  inferInstanceAs
    (Decidable (winner ∈ ps ∧
      activeAt winner date = true ∧
      winner.tier.rank = topRank ps ∧
      ∀ p ∈ ps, activeAt p date = true →
        p.tier.rank ≤ winner.tier.rank ∧
        (p.tier.rank = winner.tier.rank →
          p.effectiveFrom ≤ winner.effectiveFrom)))

/-- The Ontario Court of Appeal's 1995 ruling in the Rizzo
litigation: the appellate tier, adopting the narrow
reading, code 0. -/
def onca1995 : Precedent where
  id := 1
  tier := CourtTier.appellateCourt
  effectiveFrom := 19950101
  supersededOn := none
  readingCode := 0

/-- The Supreme Court of Canada's ruling in Rizzo & Rizzo
Shoes Ltd. (Re), [1998] 1 S.C.R. 27, decided January 22,
1998: the supreme tier, adopting the contextual reading,
code 1. -/
def scc1998 : Precedent where
  id := 2
  tier := CourtTier.supremeCourt
  effectiveFrom := 19980122
  supersededOn := none
  readingCode := 1

/-- The Rizzo authority graph: the two rulings on the one
provision, in the order they were decided. -/
def rizzoGraph : List Precedent := [onca1995, scc1998]

/-- In June 1996 the appellate ruling is active but the
graph's top tier, the Supreme Court, is not: resolution
closes nothing. -/
theorem resolve_rizzo_1996_none :
    resolve rizzoGraph 19960601 = none := by
  decide

/-- The closing selection in June 1996 is likewise none:
a lower-tier ruling alone leaves the question open, which
is the state the checker reports as undecided. -/
theorem resolveClosing_rizzo_1996 :
    resolveClosing rizzoGraph 19960601 = none := by
  decide

/-- In February 1998 the Supreme Court ruling is active
and sits at the graph's top rank, so resolution selects
it. -/
theorem resolve_rizzo_1998 :
    resolve rizzoGraph 19980201 = some scc1998 := by
  decide

/-- The closing selection in February 1998 is the Supreme
Court ruling: the contextual reading, code 1, governs from
then on. -/
theorem resolveClosing_rizzo_1998 :
    resolveClosing rizzoGraph 19980201 = some scc1998 := by
  decide

/-- The 1998 selection also satisfies the resolution rule
stated as a predicate. -/
theorem selects_rizzo_1998 :
    selects rizzoGraph 19980201 scc1998 := by
  decide

/-- The appellate ruling is not a closing selection in
1996: its rank, 3, is below the graph's top rank, 4, even
though it is the only active precedent at that date. -/
theorem not_selects_onca_1996 :
    ¬ selects rizzoGraph 19960601 onca1995 := by
  decide
