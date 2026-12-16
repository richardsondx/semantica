namespace LawLib.Defeasible

structure Literal where
  atom : Nat
  sign : Bool
  deriving DecidableEq, Repr
def opposite (l : Literal) := Literal.mk l.atom (!l.sign)

inductive Kind where
  | strict | defaultRule | defeater
  deriving DecidableEq, Repr
structure Rule where
  id : Nat
  kind : Kind
  premises : List Literal
  head : Literal
  deriving DecidableEq, Repr

abbrev Edges := List (Nat × Nat)
def reaches (es : Edges) : Nat → Nat → Nat → Bool
  | 0, _, _ => false
  | n+1, a, b => es.any fun (x,y) => decide (x = a) &&
      (decide (y = b) || reaches es n y b)

structure Query where
  facts : List Literal
  rules : List Rule
  priority : Edges
  goal : Literal

def graphOK (q : Query) :=
  let ids := q.rules.map Rule.id
  ids.eraseDups.length == ids.length &&
  q.rules.all (fun r => r.premises.all (fun p => decide (p.atom < r.head.atom))) &&
  q.priority.all (fun (a,b) => decide (a ∈ ids ∧ b ∈ ids)) &&
  ids.all (fun i => !reaches q.priority ids.length i i)

def beats (es : Edges) (r s : Rule) :=
  s.head != opposite r.head || reaches es es.length r.id s.id

/-- Single-rule defeat. One supporting rule must beat every opponent. -/
def wins (es : Edges) (rs : List Rule) (g : Literal) :=
  rs.any fun r => decide (r.head = g ∧ r.kind = .defaultRule) && rs.all (beats es r)

def supported (es : Edges) (rs : List Rule) (g : Literal) :=
  ∃ r ∈ rs, (r.head = g ∧ r.kind = .defaultRule) ∧ ∀ s ∈ rs, beats es r s = true

theorem wins_iff (es : Edges) (rs : List Rule) (g : Literal) :
    wins es rs g = true ↔ supported es rs g := by
  simp [wins, supported, List.any_eq_true, List.all_eq_true]

theorem invariant (es : Edges) (rs ss : List Rule) (g : Literal) (p : rs.Perm ss) :
    wins es rs g = wins es ss g := by
  apply Bool.eq_iff_iff.mpr
  simp only [wins_iff, supported, p.mem_iff]

theorem no_pure_defeat (es : Edges) (rs : List Rule) (g : Literal)
    (h : ∀ r ∈ rs, r.kind = .defeater) : wins es rs g = false := by
  apply Bool.eq_false_iff.mpr
  intro pos
  obtain ⟨r,hr,⟨_,hk⟩,_⟩ := (wins_iff ..).mp pos
  simp [h r hr] at hk

def applicable (rules : List Rule) (known : List Literal) :=
  rules.filter fun r => r.premises.all (fun p => decide (p ∈ known))

def closure (q : Query) : Nat → List Literal
  | 0 => q.facts
  | n+1 =>
    let prev := closure q n
    (prev ++ ((applicable q.rules prev).filter (·.kind == .strict) |>.map Rule.head)).eraseDups

def strictFacts (q : Query) := (closure q q.rules.length).eraseDups
def valid (q : Query) := graphOK q && (strictFacts q).all fun l =>
  decide (opposite l ∉ strictFacts q)

-- Numeric atom order is the premise stratification certificate.
def active (q : Query) (known : List Literal) (i : Nat) :=
  (applicable q.rules known).filter fun r => r.head.atom == i && r.kind != .strict

/-- Only default heads can extend the strict closure. Visit each such
    stratum once, in dependency order, even when identifiers are sparse. -/
def lower (q : Query) (limit : Nat) : List Literal :=
  let heads := q.rules.filterMap fun r =>
    if r.kind == .defaultRule && decide (r.head.atom < limit) then some r.head.atom else none
  let ordered := heads.eraseDups.foldl (fun (xs : List Nat) i =>
    let parts := xs.partition (fun x => decide (x < i))
    parts.1 ++ i :: parts.2) []
  ordered.foldl (fun prev i =>
    let rs := active q prev i
    prev ++ [Literal.mk i true, Literal.mk i false].filter fun g =>
      decide (opposite g ∉ prev) && wins q.priority rs g) (strictFacts q)

def pool (q : Query) := active q (lower q q.goal.atom) q.goal.atom
def check (q : Query) :=
  valid q && (decide (q.goal ∈ strictFacts q) ||
    (decide (opposite q.goal ∉ strictFacts q) && wins q.priority (pool q) q.goal))
def holds (q : Query) := valid q = true ∧ (q.goal ∈ strictFacts q ∨
  (opposite q.goal ∉ strictFacts q ∧ supported q.priority (pool q) q.goal))
theorem correct (q : Query) : holds q ↔ check q = true := by
  simp [holds, check, wins_iff]

inductive Status where
  | invalid | supported | opposed | conflict | unknown
  deriving DecidableEq, Repr
def resolve (q : Query) : Status :=
  if !valid q then .invalid
  else if check q then .supported
  else if check {q with goal := opposite q.goal} then .opposed
  else if (pool q).any (fun r => r.kind == .defaultRule) then .conflict
  else .unknown

def explain (q : Query) :=
  let rs := pool q
  let parts := rs.partition fun r => valid q && r.kind == .defaultRule &&
    decide (opposite r.head ∉ strictFacts q) && rs.all (beats q.priority r)
  (resolve q, parts.1.map Rule.id, parts.2.map Rule.id)
end LawLib.Defeasible
