/-
SemanticaKernel.lean

A Lean 4 model of Semantica's kernel decision procedure, with the
core soundness theorems proved inside Lean's own kernel.

Scope, stated plainly: this models the decision procedure of the
Python kernel (semantica/kernel.py) over the SIR fragment:
comparisons of integer variables against constants, generalized
comparisons between two arithmetic terms (`cmpT`, built from
variables, integer constants, and add/sub/mul/min/max), boolean
variables, constants, and/or/not, the `unless` suspension form,
prioritized decision lists (modelled as right-nested `branch`
chains, which is exactly the Python flat list in nesting order),
and deontic modality (obligation, permission, prohibition, or a
bare claim). The procedure is decided by exhaustive enumeration
over an explicit list of worlds under explicit assumptions.

One named difference from the Python semantics: Python terms are
exact rationals (fractional constants, percentages, and division
by a constant folded into multiplication by its reciprocal),
while this mirror is the integer fragment only. `Term.const`
takes an `Int`, and `Term` has no division constructor, so a
Python term whose value can be non-integral has no counterpart
here. On terms whose values stay integral the two agree.

It does not model the Python code itself, the grounding layer, or
certificates. What it proves is that the *decision procedure's
design* is sound: a VERIFIED verdict means agreement on every
admissible world, a REFUTED verdict carries a genuine
counterexample (a distinguishing world, or an admissible world
where the two claims carry different deontic force), and an
INCONSISTENT verdict means the assumptions admit no world.

Boundary.checkAll adds a Lean-only all-worlds decision procedure
for threshold expressions. Its examples are checked below. The
Python test invokes Lean and checks that the theorems are present.
It does not establish equivalence with the Python implementation.
-/

namespace Semantica

/-- Comparison operators of the fragment. -/
inductive CmpOp where
  | ge | gt | le | lt | eq | ne
deriving DecidableEq, Repr

def CmpOp.apply : CmpOp → Int → Int → Bool
  | .ge, a, b => a >= b
  | .gt, a, b => a > b
  | .le, a, b => a <= b
  | .lt, a, b => a < b
  | .eq, a, b => a == b
  | .ne, a, b => a != b

/-- Deontic force. A bare expression carries `plain`. -/
inductive Mode where
  | plain
  | obligation
  | permission
  | prohibition
deriving DecidableEq, Repr

/-- Arithmetic terms, mirroring the Python SIR term grammar
(`Expr.arith` over variables and constants) restricted to the
integer fragment: a term is a variable, an integer constant, or
add/sub/mul/min/max over terms. Python terms range over exact
rationals; see the header comment for the named difference. -/
inductive Term where
  | var (name : String)
  | const (n : Int)
  | add (a b : Term)
  | sub (a b : Term)
  | mul (a b : Term)
  | min (a b : Term)
  | max (a b : Term)
deriving DecidableEq, Repr

/-- The modelled SIR fragment. A decision list is a right-nested
chain of `branch guard outcome rest`, ending in a default
expression: the first guard that holds decides. `cmpT` is the
generalized comparison of two arithmetic terms; the older `cmp`
is a variable against a constant. -/
inductive Expr where
  | cmp (var : String) (op : CmpOp) (value : Int)
  | cmpT (lhs rhs : Term) (op : CmpOp)
  | var (name : String)
  | const (b : Bool)
  | and (a b : Expr)
  | or (a b : Expr)
  | not (a : Expr)
  | unless (base exception : Expr)
  | branch (guard outcome rest : Expr)
  | modal (mode : Mode) (inner : Expr)
deriving DecidableEq, Repr

/-- A world assigns integers to comparison variables and booleans
to boolean variables. -/
structure World where
  ints : String → Int
  bools : String → Bool

instance : Inhabited World := ⟨⟨fun _ => 0, fun _ => false⟩⟩

/-- Term evaluation: variables read the world's integer
assignment, constants are themselves, and the operators are the
integer operations. On integer-valued terms this agrees with the
Python kernel's exact rational `eval_term`. -/
def Term.eval : Term → World → Int
  | .var name, w => w.ints name
  | .const n, _ => n
  | .add a b, w => Term.eval a w + Term.eval b w
  | .sub a b, w => Term.eval a w - Term.eval b w
  | .mul a b, w => Term.eval a w * Term.eval b w
  | .min a b, w => if Term.eval a w ≤ Term.eval b w then Term.eval a w else Term.eval b w
  | .max a b, w => if Term.eval a w ≤ Term.eval b w then Term.eval b w else Term.eval a w

def eval : Expr → World → Bool
  | .cmp v op n, w => op.apply (w.ints v) n
  | .cmpT lhs rhs op, w => op.apply (Term.eval lhs w) (Term.eval rhs w)
  | .var name, w => w.bools name
  | .const b, _ => b
  | .and a b, w => eval a w && eval b w
  | .or a b, w => eval a w || eval b w
  | .not a, w => !(eval a w)
  | .unless base exception, w => if eval exception w then true else eval base w
  | .branch guard outcome rest, w =>
      if eval guard w then eval outcome w else eval rest w
  | .modal _ inner, w => eval inner w

/-- The legacy variable-against-constant comparison is exactly
the generalized term comparison of a variable term against a
constant term, so every result proved over `eval` covers both
forms with no separate argument. -/
theorem eval_cmp_eq_cmpT (v : String) (op : CmpOp) (n : Int) (w : World) :
    eval (.cmp v op n) w = eval (.cmpT (.var v) (.const n) op) w := rfl

/-- The deontic force of a claim and its propositional content.
Force is compared structurally by the kernel, never by
evaluation; evaluation sees only content. -/
def splitModal : Expr → Mode × Expr
  | .modal m e => (m, e)
  | e => (.plain, e)

theorem eval_splitModal (e : Expr) (w : World) :
    eval (splitModal e).2 w = eval e w := by
  cases e <;> rfl

def admissible (asm : List Expr) (w : World) : Bool :=
  asm.all (fun a => eval a w)

inductive Verdict where
  | verified
  | refuted (witness : World)
  | inconsistent

/-- The admissible worlds: in the domain, satisfying the assumptions. -/
def admWorlds (worlds : List World) (asm : List Expr) : List World :=
  worlds.filter (fun w => admissible asm w)

/-- The admissible worlds where the two expressions differ. -/
def diffWorlds (ref cand : Expr) (worlds : List World) (asm : List Expr) :
    List World :=
  (admWorlds worlds asm).filter (fun w => eval ref w != eval cand w)

/-- The decision procedure, mirroring the Python kernel: an empty
admissible set is INCONSISTENT; differing deontic force is
REFUTED at the first admissible world; a distinguishing
admissible world is a counterexample; otherwise the expressions
agree everywhere admissible. -/
def checkEquiv (ref cand : Expr) (worlds : List World) (asm : List Expr) :
    Verdict :=
  if (admWorlds worlds asm).isEmpty then .inconsistent
  else if (splitModal ref).1 = (splitModal cand).1 then
    if (diffWorlds (splitModal ref).2 (splitModal cand).2 worlds asm).isEmpty
      then .verified
    else .refuted (diffWorlds (splitModal ref).2 (splitModal cand).2 worlds asm).head!
  else .refuted (admWorlds worlds asm).head!

theorem mem_adm {worlds : List World} {asm : List Expr} {w : World} :
    w ∈ admWorlds worlds asm ↔ w ∈ worlds ∧ admissible asm w = true :=
  List.mem_filter

theorem mem_diff {ref cand : Expr} {worlds : List World} {asm : List Expr}
    {w : World} :
    w ∈ diffWorlds ref cand worlds asm ↔
    (w ∈ worlds ∧ admissible asm w = true) ∧ eval ref w ≠ eval cand w := by
  unfold diffWorlds
  constructor
  · intro h
    obtain ⟨hadm, hne⟩ := List.mem_filter.mp h
    obtain ⟨hw, ha⟩ := List.mem_filter.mp hadm
    exact ⟨⟨hw, ha⟩, by
      have : (eval ref w != eval cand w) = true := hne
      simpa using this⟩
  · intro h
    obtain ⟨⟨hw, ha⟩, hne⟩ := h
    apply List.mem_filter.mpr
    constructor
    · exact List.mem_filter.mpr ⟨hw, ha⟩
    · have : eval ref w ≠ eval cand w := hne
      simp [this]

private theorem nonempty_of_mem {l : List World} {w : World}
    (h : w ∈ l) : l.isEmpty = false := by
  cases h2 : l.isEmpty with
  | false => rfl
  | true =>
    rw [List.isEmpty_iff] at h2
    rw [h2] at h
    simp at h

private theorem mem_of_head! {l : List World} (hne : l.isEmpty = false) :
    l.head! ∈ l := by
  have hne' : l ≠ [] := by
    intro hnil
    rw [hnil] at hne
    simp at hne
  obtain ⟨d, ds, hds⟩ := List.exists_cons_of_ne_nil (l := l) hne' 
  have : l.head! = d := by rw [hds]; rfl
  rw [this, hds]
  exact List.mem_cons_self

/-- Soundness: VERIFIED means the candidate and the reference
agree, in content and in deontic force, on every admissible world
in the declared domain. -/
theorem verified_sound (ref cand : Expr) (worlds : List World) (asm : List Expr)
    (h : checkEquiv ref cand worlds asm = .verified) :
    ∀ w ∈ worlds, admissible asm w = true → eval ref w = eval cand w := by
  intro w hw hadm
  by_cases hne : eval ref w = eval cand w
  · exact hne
  · exfalso
    have hadm_mem : w ∈ admWorlds worlds asm := mem_adm.mpr ⟨hw, hadm⟩
    have hane := nonempty_of_mem hadm_mem
    have hdiff_mem : w ∈ diffWorlds (splitModal ref).2 (splitModal cand).2
        worlds asm := mem_diff.mpr ⟨⟨hw, hadm⟩, fun hcon => hne (by
          rw [← eval_splitModal ref, ← eval_splitModal cand]
          exact hcon)⟩
    have hdne := nonempty_of_mem hdiff_mem
    unfold checkEquiv at h
    simp only [hane, Bool.false_eq_true, if_false] at h
    by_cases hm : (splitModal ref).1 = (splitModal cand).1
    · rw [if_pos hm] at h
      simp only [hdne, Bool.false_eq_true, if_false] at h
      exact Verdict.noConfusion h
    · rw [if_neg hm] at h
      exact Verdict.noConfusion h

/-- Counterexample validity: REFUTED carries a world in the
domain, satisfying the assumptions, that witnesses the failure:
either the two claims carry different deontic force, or their
contents genuinely differ there. -/
theorem refuted_valid (ref cand : Expr) (worlds : List World) (asm : List Expr)
    (w : World) (h : checkEquiv ref cand worlds asm = .refuted w) :
    w ∈ worlds ∧ admissible asm w = true ∧
    ((splitModal ref).1 ≠ (splitModal cand).1 ∨
     eval ref w ≠ eval cand w) := by
  unfold checkEquiv at h
  by_cases hempty : (admWorlds worlds asm).isEmpty
  · simp [hempty] at h
  · have hane : (admWorlds worlds asm).isEmpty = false := by
      cases h2 : (admWorlds worlds asm).isEmpty with
      | false => rfl
      | true => exact absurd h2 hempty
    simp only [hane, Bool.false_eq_true, if_false] at h
    by_cases hm : (splitModal ref).1 = (splitModal cand).1
    · rw [if_pos hm] at h
      by_cases hdiff : (diffWorlds (splitModal ref).2 (splitModal cand).2
          worlds asm).isEmpty
      · simp only [hdiff, if_true] at h
        exact Verdict.noConfusion h
      · have hdne : (diffWorlds (splitModal ref).2 (splitModal cand).2
            worlds asm).isEmpty = false := by
          cases h2 : (diffWorlds (splitModal ref).2 (splitModal cand).2
              worlds asm).isEmpty with
          | false => rfl
          | true => exact absurd h2 hdiff
        simp only [hdne, Bool.false_eq_true, if_false] at h
        have hw_eq : (diffWorlds (splitModal ref).2 (splitModal cand).2
            worlds asm).head! = w := Verdict.refuted.inj h
        have hmem := mem_of_head! hdne
        rw [hw_eq] at hmem
        obtain ⟨⟨hworld, hadm⟩, hne⟩ := mem_diff.mp hmem
        refine ⟨hworld, hadm, Or.inr ?_⟩
        intro hcon
        apply hne
        rwa [← eval_splitModal ref, ← eval_splitModal cand] at hcon
    · rw [if_neg hm] at h
      have hw_eq : (admWorlds worlds asm).head! = w := Verdict.refuted.inj h
      have hmem := mem_of_head! hane
      rw [hw_eq] at hmem
      obtain ⟨hworld, hadm⟩ := mem_adm.mp hmem
      exact ⟨hworld, hadm, Or.inl hm⟩

/-- Non-vacuity: INCONSISTENT holds exactly when the assumptions
admit no world in the domain. -/
theorem inconsistent_iff (ref cand : Expr) (worlds : List World)
    (asm : List Expr) :
    checkEquiv ref cand worlds asm = .inconsistent ↔
    ∀ w ∈ worlds, admissible asm w = false := by
  constructor
  · intro h w hw
    unfold checkEquiv at h
    by_cases hempty : (admWorlds worlds asm).isEmpty
    · have hmem : w ∉ admWorlds worlds asm := by
        rw [List.isEmpty_iff] at hempty
        rw [hempty]
        simp
      have hnot : ¬ (admissible asm w = true) := by
        intro ha
        exact hmem (mem_adm.mpr ⟨hw, ha⟩)
      simpa using hnot
    · have hane : (admWorlds worlds asm).isEmpty = false := by
        cases h2 : (admWorlds worlds asm).isEmpty with
        | false => rfl
        | true => exact absurd h2 hempty
      simp only [hane, Bool.false_eq_true, if_false] at h
      by_cases hm : (splitModal ref).1 = (splitModal cand).1
      · rw [if_pos hm] at h
        by_cases hdiff : (diffWorlds (splitModal ref).2 (splitModal cand).2
            worlds asm).isEmpty
        · simp only [hdiff, if_true] at h
          exact Verdict.noConfusion h
        · have hdne : (diffWorlds (splitModal ref).2 (splitModal cand).2
              worlds asm).isEmpty = false := by
            cases h2 : (diffWorlds (splitModal ref).2 (splitModal cand).2
                worlds asm).isEmpty with
            | false => rfl
            | true => exact absurd h2 hdiff
          simp only [hdne, Bool.false_eq_true, if_false] at h
          exact Verdict.noConfusion h
      · rw [if_neg hm] at h
        exact Verdict.noConfusion h
  · intro hall
    unfold checkEquiv
    have hempty : (admWorlds worlds asm).isEmpty = true := by
      rw [List.isEmpty_iff]
      unfold admWorlds
      rw [List.filter_eq_nil_iff]
      intro w hw hcontra
      simp [hall w hw] at hcontra
    simp [hempty]


/-- Exact characterization for every expression in this model, including
arbitrarily nested decision lists. Only OUTERMOST force is compared. -/
theorem verified_iff (r c : Expr) (ws : List World) (a : List Expr) :
    checkEquiv r c ws a = .verified ↔
    (∃ w ∈ ws, admissible a w = true) ∧
    (splitModal r).1 = (splitModal c).1 ∧
    ∀ w ∈ ws, admissible a w = true → eval r w = eval c w := by
  constructor
  · intro h
    refine ⟨?_, ?_, verified_sound r c ws a h⟩
    · apply Classical.byContradiction
      intro hn
      have hi : checkEquiv r c ws a = .inconsistent :=
        (inconsistent_iff r c ws a).mpr (by
          intro w hw
          cases ha : admissible a w with
          | false => rfl
          | true => exact False.elim (hn ⟨w, hw, ha⟩))
      rw [h] at hi
      contradiction
    · unfold checkEquiv at h
      split at h
      · contradiction
      · split at h
        · assumption
        · contradiction
  · rintro ⟨⟨w,hw,ha⟩,hm,he⟩
    cases h : checkEquiv r c ws a with
    | verified => rfl
    | inconsistent =>
      have h0 := (inconsistent_iff r c ws a).mp h w hw
      simp [ha] at h0
    | refuted v =>
      obtain ⟨hv,had,hd⟩ := refuted_valid r c ws a v h
      exact False.elim (hd.elim (fun hne => hne hm) (fun hne => hne (he v hv had)))

namespace Boundary

/-- Two inputs lie on the same side of a cut, including equality. -/
def Same (x y k : Int) : Prop := (x < k ↔ y < k) ∧ (x > k ↔ y > k)

def samples (ks : List Int) : List Int :=
  0 :: ks.flatMap (fun k => [k-1, k, k+1])

/-- If the existing representative disagrees on a new threshold, move
towards x to the nearest point on x's side. No old cut is crossed. -/
theorem covered (ks : List Int) (x : Int) :
    ∃ y ∈ samples ks, ∀ k ∈ ks, Same x y k := by
  induction ks with
  | nil => exact ⟨0, by simp [samples], by simp⟩
  | cons n ks ih =>
    obtain ⟨y,hy,hold⟩ := ih
    let z := if x < n then min y (n-1) else if x > n then max y (n+1) else n
    have hz : z = y ∨ z = n-1 ∨ z = n ∨ z = n+1 := by
      unfold z
      split <;> try split
      all_goals omega
    refine ⟨z, ?_, ?_⟩
    · simp [samples] at hy ⊢
      grind
    · intro k hk
      rcases List.mem_cons.mp hk with h|h
      · subst k
        unfold Same z
        split <;> try split
        all_goals omega
      · have hp := hold k h
        unfold Same at hp ⊢
        unfold z
        split <;> try split
        all_goals omega

/-- Reject arithmetic comparisons between terms. Their boundaries can move. -/
def supported : Expr → Bool
  | .cmpT .. => false
  | .and a b | .or a b | .unless a b => supported a && supported b
  | .branch a b c => supported a && supported b && supported c
  | .not a | .modal _ a => supported a
  | _ => true

/-- Zero is a harmless dummy cut for boolean variables. -/
def deps : Expr → List (String × Int)
  | .cmp v _ k => [(v,k)]
  | .var v => [(v,0)]
  | .and a b | .or a b | .unless a b => deps a ++ deps b
  | .branch a b c => deps a ++ deps b ++ deps c
  | .not a | .modal _ a => deps a
  | _ => []

def Matches (w u : World) (d : String × Int) : Prop :=
  Same (w.ints d.1) (u.ints d.1) d.2 ∧ w.bools d.1 = u.bools d.1

theorem stable (e : Expr) (w u : World) (hs : supported e = true)
    (h : ∀ d ∈ deps e, Matches w u d) : eval e w = eval e u := by
  induction e with
  | cmp v op k =>
    have hp := (h (v,k) (by simp [deps])).1
    change Same (w.ints v) (u.ints v) k at hp
    unfold Same at hp
    cases op <;> simp [eval, CmpOp.apply] <;> grind
  | var v => exact (h (v,0) (by simp [deps])).2
  | cmpT => simp [supported] at hs
  | const => rfl
  | _ =>
    simp only [supported, Bool.and_eq_true] at hs
    simp only [deps, List.mem_append] at h
    simp only [eval]
    grind

def setAt (w : World) (v : String) (z : Int) (b : Bool) : World :=
  ⟨fun i => if i = v then z else w.ints i, fun i => if i = v then b else w.bools i⟩

def grid (ks : List Int) : List String → List World
  | [] => [default]
  | v :: vs => (grid ks vs).flatMap fun w =>
      (samples ks).flatMap fun z => [setAt w v z true, setAt w v z false]

theorem represents (ks : List Int) (vs : List String) (w : World) :
    ∃ u ∈ grid ks vs, ∀ v ∈ vs, ∀ k ∈ ks, Matches w u (v,k) := by
  induction vs with
  | nil => exact ⟨default, by simp [grid], by simp⟩
  | cons v vs ih =>
    obtain ⟨u,hu,h⟩ := ih
    obtain ⟨z,hz,hs⟩ := covered ks (w.ints v)
    refine ⟨setAt u v z (w.bools v), ?_, ?_⟩
    · rw [grid]
      apply List.mem_flatMap.mpr
      refine ⟨u,hu,List.mem_flatMap.mpr ⟨z,hz,?_⟩⟩
      cases w.bools v <;> simp
    · intro i hi k hk
      by_cases he : i = v
      · subst i
        simp [Matches,setAt,hs k hk]
      · have hp := h i ((List.mem_cons.mp hi).resolve_left he) k hk
        simpa [Matches,setAt,he] using hp

private def unique [DecidableEq α] : List α → List α
  | [] => []
  | x :: xs => if x ∈ xs then unique xs else x :: unique xs

private theorem keep [DecidableEq α] {x : α} {xs : List α} (h : x ∈ xs) :
    x ∈ unique xs := by
  induction xs with
  | nil => contradiction
  | cons y ys ih =>
    rw [unique]
    split <;> simp only [List.mem_cons] at * <;> grind

/-- All cuts and all variables, including those in the assumptions. -/
def casesFor (es : List Expr) : List World :=
  let ds := es.flatMap deps
  grid (unique (ds.map Prod.snd)) (unique (ds.map Prod.fst))

theorem representative (es : List Expr) (ok : es.all supported = true) (w : World) :
    ∃ u ∈ casesFor es, ∀ e ∈ es, eval e w = eval e u := by
  let ds := es.flatMap deps
  obtain ⟨u,hu,h⟩ := represents (unique (ds.map Prod.snd)) (unique (ds.map Prod.fst)) w
  refine ⟨u,hu,?_⟩
  intro e he
  apply stable e w u (List.all_eq_true.mp ok e he)
  intro d hd
  have hm : d ∈ ds := List.mem_flatMap.mpr ⟨e,he,hd⟩
  exact h d.1 (keep (List.mem_map_of_mem (f := Prod.fst) hm))
    d.2 (keep (List.mem_map_of_mem (f := Prod.snd) hm))

/-- Finite execution, but a statement about ALL integer and boolean worlds. -/
theorem unbounded_iff (r c : Expr) (a : List Expr)
    (ok : (r :: c :: a).all supported = true) :
    checkEquiv r c (casesFor (r :: c :: a)) a = .verified ↔
    (∃ w, admissible a w = true) ∧ (splitModal r).1 = (splitModal c).1 ∧
    ∀ w, admissible a w = true → eval r w = eval c w := by
  have transfer : ∀ w, ∃ u ∈ casesFor (r :: c :: a),
      admissible a w = admissible a u ∧ eval r w = eval r u ∧ eval c w = eval c u := by
    intro w
    obtain ⟨u,hu,h⟩ := representative _ ok w
    refine ⟨u,hu,?_,h r (by simp),h c (by simp)⟩
    apply Bool.eq_iff_iff.mpr
    simp only [admissible, List.all_eq_true]
    constructor <;> intro hall e he
    · rw [← h e (by simp [he])]
      exact hall e he
    · rw [h e (by simp [he])]
      exact hall e he
  rw [verified_iff]
  constructor
  · rintro ⟨⟨w,_,ha⟩,hm,he⟩
    refine ⟨⟨w,ha⟩,hm,?_⟩
    intro x hx
    obtain ⟨u,hu,h1,h2,h3⟩ := transfer x
    rw [h2,h3]
    exact he u hu (h1.symm.trans hx)
  · rintro ⟨⟨w,hw⟩,hm,he⟩
    obtain ⟨u,hu,h1,_,_⟩ := transfer w
    exact ⟨⟨u,hu,h1.symm.trans hw⟩,hm,fun x _ hx => he x hx⟩

/-- A modal tag is allowed only at the outermost level of a reading. -/
def bare : Expr → Bool
  | .modal .. => false
  | .and a b | .or a b | .unless a b => bare a && bare b
  | .branch a b c => bare a && bare b && bare c
  | .not a => bare a
  | _ => true

def eligible (r c : Expr) (a : List Expr) : Bool :=
  (r :: c :: a).all supported && bare (splitModal r).2 &&
    bare (splitModal c).2 && a.all bare

/-- none denotes a refusal, distinct from inconsistent premises. -/
def checkAll (r c : Expr) (a : List Expr) : Option Verdict :=
  if eligible r c a then some (checkEquiv r c (casesFor (r :: c :: a)) a)
  else none

theorem checkAll_verified_iff (r c : Expr) (a : List Expr) :
    checkAll r c a = some .verified ↔
    eligible r c a = true ∧ (∃ w, admissible a w = true) ∧
    (splitModal r).1 = (splitModal c).1 ∧
    ∀ w, admissible a w = true → eval r w = eval c w := by
  unfold checkAll
  split
  · next h =>
      have ok := h
      simp only [eligible, Bool.and_eq_true] at ok
      simp only [Option.some.injEq, h, true_and]
      exact unbounded_iff r c a ok.1.1.1
  · next h => simp [h]

theorem checkAll_refuted_valid (r c : Expr) (a : List Expr) (w : World)
    (h : checkAll r c a = some (.refuted w)) :
    admissible a w = true ∧
    ((splitModal r).1 ≠ (splitModal c).1 ∨ eval r w ≠ eval c w) := by
  unfold checkAll at h
  split at h
  · exact (refuted_valid r c _ a w (Option.some.inj h)).2
  · contradiction

/-- Executable regression checks, including negative controls. -/
private def ageRule := Expr.cmp "age" .ge 18
private def tooStrict := Expr.cmp "age" .gt 18

example : checkAll ageRule (.cmp "age" .gt 17) [] = some .verified := by rfl

example : checkAll ageRule tooStrict [.cmp "age" .ne 18] = some .verified := by rfl

example : checkAll ageRule ageRule [.const false] = some .inconsistent := by rfl

example : checkAll ageRule (.cmpT (.var "age") (.var "limit") .ge) [] = none := by rfl

example : checkAll ageRule (.not (.modal .permission ageRule)) [] = none := by rfl

example : checkAll (.unless ageRule (.var "exempt"))
    (.branch (.var "exempt") (.const true) ageRule) [] = some .verified := by rfl

private def witnessAge : Option Verdict → Option Int
  | some (.refuted w) => some (w.ints "age")
  | _ => none

example : witnessAge (checkAll ageRule tooStrict []) = some 18 := by rfl

example : witnessAge (checkAll (.modal .permission ageRule)
    (.modal .obligation ageRule) [.cmp "age" .eq 1000000]) = some 1000000 := by rfl

#print axioms checkAll_verified_iff
#print axioms checkAll_refuted_valid

end Boundary




end Semantica
