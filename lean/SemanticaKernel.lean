/-
SemanticaKernel.lean

A Lean 4 model of Semantica's kernel decision procedure, with the
core soundness theorems proved inside Lean's own kernel.

Scope, stated plainly: this models the decision procedure of the
Python kernel (semantica/kernel.py) over the SIR fragment:
comparisons of rational variables against constants, generalized
comparisons between two arithmetic terms (`cmpT`, built from
variables, rational constants, and add/sub/mul/min/max), boolean
variables, constants, and/or/not, the `unless` suspension form,
prioritized decision lists (modelled as right-nested `branch`
chains, which is exactly the Python flat list in nesting order),
and deontic modality (obligation, permission, prohibition, power,
immunity, exemption, or a bare claim). The procedure is decided
by exhaustive enumeration over an explicit list of worlds under
explicit assumptions.

Python terms are exact rationals: fractional constants,
percentages, and division by a constant folded into
multiplication by its reciprocal. `Term.const` takes a `Rat`, so
every such term has a counterpart here, and the integer fragment
is the special case where every constant and every world value
is an integer. `Term` has no division constructor, and no Python
term needs one, because the folding happens before this model.
String-valued comparisons stay outside this model: `cmp` and
`cmpT` compare rationals, and enum labels and dates have no
counterpart here.

Deontic force is compared at the top level and inside the
claim, as a multiset of modal subterms whose contents are
canonicalized with conjunction and disjunction order normalized.
That is the Python kernel's skeleton check, stated in Lean.

It does not model the Python code itself, the grounding layer, or
certificates. What it proves is that the *decision procedure's
design* is sound: a VERIFIED verdict means agreement on every
admissible world, a REFUTED verdict carries a genuine
counterexample (a distinguishing world, or an admissible world
where the two claims carry different deontic force), and an
INCONSISTENT verdict means the assumptions admit no world.

The second half of this file defines the typed translation
language (TTerm, SIRP, TEval, evalP). The Lean bridge proves each
translation against evalP. The embedding theorems (TEval_ofTerm
and evalP_ofExpr) bind the typed language to this kernel model
on the shared fragment, so the two semantics cannot drift apart.

The Python kernel and this model are kept in correspondence by
the shared test vectors in tests/test_lean_kernel.py and by the
differential campaign in tests/test_python_lean_differential.py.

Boundary.checkAll adds a Lean-only all-worlds decision procedure
for threshold expressions over integer worlds. Its examples are
checked below. The Python test invokes Lean and checks that the
theorems are present. It does not establish equivalence with the
Python implementation.
-/

namespace Semantica

/-- Comparison operators of the fragment. -/
inductive CmpOp where
  | ge | gt | le | lt | eq | ne
deriving DecidableEq, Repr

def CmpOp.apply : CmpOp → Rat → Rat → Bool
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
  | power
  | immunity
  | exemption
deriving DecidableEq, Repr

/-- Arithmetic terms, mirroring the Python SIR term grammar
(`Expr.arith` over variables and constants) restricted to the
integer fragment: a term is a variable, an integer constant, or
add/sub/mul/min/max over terms. Python terms range over exact
rationals; see the header comment for the named difference. -/
inductive Term where
  | var (name : String)
  | const (q : Rat)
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
  | cmp (var : String) (op : CmpOp) (value : Rat)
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
  vals : String → Rat
  bools : String → Bool

instance : Inhabited World := ⟨⟨fun _ => 0, fun _ => false⟩⟩

/-- Term evaluation: variables read the world's integer
assignment, constants are themselves, and the operators are the
integer operations. On integer-valued terms this agrees with the
Python kernel's exact rational `eval_term`. -/
def Term.eval : Term → World → Rat
  | .var name, w => w.vals name
  | .const n, _ => n
  | .add a b, w => Term.eval a w + Term.eval b w
  | .sub a b, w => Term.eval a w - Term.eval b w
  | .mul a b, w => Term.eval a w * Term.eval b w
  | .min a b, w => if Term.eval a w ≤ Term.eval b w then Term.eval a w else Term.eval b w
  | .max a b, w => if Term.eval a w ≤ Term.eval b w then Term.eval b w else Term.eval a w

def eval : Expr → World → Bool
  | .cmp v op n, w => op.apply (w.vals v) n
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

/-- A comparison operator as a string, for canonical keys. -/
def opKey : CmpOp → String
  | .ge => "ge" | .gt => "gt" | .le => "le" | .lt => "lt"
  | .eq => "eq" | .ne => "ne"

/-- A mode as a string, for canonical keys. -/
def modeKey : Mode → String
  | .plain => "plain" | .obligation => "obligation"
  | .permission => "permission" | .prohibition => "prohibition"
  | .power => "power" | .immunity => "immunity" | .exemption => "exemption"

/-- A term as a canonical string. Argument order is kept:
arithmetic is ordered, as in the Python canonical form. -/
def termKey : Term → String
  | .var v => "var(" ++ v ++ ")"
  | .const q => "const(" ++ toString q ++ ")"
  | .add a b => "add(" ++ termKey a ++ "," ++ termKey b ++ ")"
  | .sub a b => "sub(" ++ termKey a ++ "," ++ termKey b ++ ")"
  | .mul a b => "mul(" ++ termKey a ++ "," ++ termKey b ++ ")"
  | .min a b => "min(" ++ termKey a ++ "," ++ termKey b ++ ")"
  | .max a b => "max(" ++ termKey a ++ "," ++ termKey b ++ ")"

def insertKey (k : String) : List String → List String
  | [] => [k]
  | x :: xs => if k ≤ x then k :: x :: xs else x :: insertKey k xs

def sortKeys : List String → List String
  | [] => []
  | k :: ks => insertKey k (sortKeys ks)

mutual
/-- A canonical string for an expression, mirroring the Python
kernel's canonical form: nested `and` trees and nested `or`
trees are flattened and their leaves sorted, so reordering a
conjunction or a disjunction keeps the same key. Every other
construct keeps its order and shape. -/
def canonKey : Expr → String
  | .cmp v op n => "cmp(" ++ v ++ "," ++ opKey op ++ "," ++ toString n ++ ")"
  | .cmpT a b op => "cmpT(" ++ termKey a ++ "," ++ opKey op ++ "," ++ termKey b ++ ")"
  | .var v => "var(" ++ v ++ ")"
  | .const b => "const(" ++ toString b ++ ")"
  | .and a b => "and[" ++ ",".intercalate (sortKeys (andKeys a ++ andKeys b)) ++ "]"
  | .or a b => "or[" ++ ",".intercalate (sortKeys (orKeys a ++ orKeys b)) ++ "]"
  | .not a => "not(" ++ canonKey a ++ ")"
  | .unless a b => "unless(" ++ canonKey a ++ "," ++ canonKey b ++ ")"
  | .branch g o r => "branch(" ++ canonKey g ++ "," ++ canonKey o ++ "," ++ canonKey r ++ ")"
  | .modal m e => "modal(" ++ modeKey m ++ "," ++ canonKey e ++ ")"

def andKeys : Expr → List String
  | .and a b => andKeys a ++ andKeys b
  | e => [canonKey e]

def orKeys : Expr → List String
  | .or a b => orKeys a ++ orKeys b
  | e => [canonKey e]
end

/-- Every modal node in an expression, as (mode, inner) pairs. -/
def modalNodes : Expr → List (Mode × Expr)
  | .cmp _ _ _ => []
  | .cmpT _ _ _ => []
  | .var _ => []
  | .const _ => []
  | .and a b => modalNodes a ++ modalNodes b
  | .or a b => modalNodes a ++ modalNodes b
  | .not a => modalNodes a
  | .unless a b => modalNodes a ++ modalNodes b
  | .branch g o r => modalNodes g ++ modalNodes o ++ modalNodes r
  | .modal m e => (m, e) :: modalNodes e

/-- The deontic skeleton of an expression: the sorted list of
its modal nodes, each rendered as mode plus the canonical key
of its content. Two expressions have the same skeleton exactly
when their modal nodes match as a multiset in force and in
canonical content. This mirrors the Python kernel's nested
skeleton check. -/
def skeletonKey (e : Expr) : List String :=
  sortKeys ((modalNodes e).map fun (m, inner) =>
    modeKey m ++ ":" ++ canonKey inner)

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
agree everywhere admissible. Deontic force is compared at the
top level (splitModal) and inside the claim (skeletonKey): a
force flip inside a conjunction refutes exactly as a top-level
force flip does, because boolean evaluation cannot see force. -/
def checkEquiv (ref cand : Expr) (worlds : List World) (asm : List Expr) :
    Verdict :=
  if (admWorlds worlds asm).isEmpty then .inconsistent
  else if (splitModal ref).1 = (splitModal cand).1 then
    if skeletonKey (splitModal ref).2 = skeletonKey (splitModal cand).2 then
      if (diffWorlds (splitModal ref).2 (splitModal cand).2 worlds asm).isEmpty
        then .verified
      else .refuted (diffWorlds (splitModal ref).2 (splitModal cand).2 worlds asm).head!
    else .refuted (admWorlds worlds asm).head!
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
      by_cases hsk : skeletonKey (splitModal ref).2
          = skeletonKey (splitModal cand).2
      · rw [if_pos hsk] at h
        simp only [hdne, Bool.false_eq_true, if_false] at h
        exact Verdict.noConfusion h
      · rw [if_neg hsk] at h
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
     skeletonKey (splitModal ref).2 ≠ skeletonKey (splitModal cand).2 ∨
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
      by_cases hsk : skeletonKey (splitModal ref).2
          = skeletonKey (splitModal cand).2
      · rw [if_pos hsk] at h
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
          refine ⟨hworld, hadm, Or.inr (Or.inr ?_)⟩
          intro hcon
          apply hne
          rwa [← eval_splitModal ref, ← eval_splitModal cand] at hcon
      · rw [if_neg hsk] at h
        have hw_eq : (admWorlds worlds asm).head! = w :=
          Verdict.refuted.inj h
        have hmem := mem_of_head! hane
        rw [hw_eq] at hmem
        obtain ⟨hworld, hadm⟩ := mem_adm.mp hmem
        exact ⟨hworld, hadm, Or.inr (Or.inl hsk)⟩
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
        by_cases hsk : skeletonKey (splitModal ref).2
            = skeletonKey (splitModal cand).2
        · rw [if_pos hsk] at h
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
        · rw [if_neg hsk] at h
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

/-- Exact characterization for every expression in this model,
including arbitrarily nested decision lists. Force is compared
at the top level and in the nested skeleton: a VERIFIED verdict
requires both to match, exactly as `checkEquiv` checks them. -/
theorem verified_iff (r c : Expr) (ws : List World) (a : List Expr) :
    checkEquiv r c ws a = .verified ↔
    (∃ w ∈ ws, admissible a w = true) ∧
    (splitModal r).1 = (splitModal c).1 ∧
    skeletonKey (splitModal r).2 = skeletonKey (splitModal c).2 ∧
    ∀ w ∈ ws, admissible a w = true → eval r w = eval c w := by
  constructor
  · intro h
    refine ⟨?_, ?_, ?_, verified_sound r c ws a h⟩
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
    · unfold checkEquiv at h
      split at h
      · contradiction
      · split at h
        · split at h
          · assumption
          · contradiction
        · contradiction
  · rintro ⟨⟨w,hw,ha⟩,hm,hsk,he⟩
    cases h : checkEquiv r c ws a with
    | verified => rfl
    | inconsistent =>
      have h0 := (inconsistent_iff r c ws a).mp h w hw
      simp [ha] at h0
    | refuted v =>
      obtain ⟨hv,had,hd⟩ := refuted_valid r c ws a v h
      exact False.elim (hd.elim (fun hne => hne hm)
        (fun hne => hne.elim (fun hs => hs hsk)
          (fun hev => hev (he v hv had))))

namespace Boundary

/-- A rational value is an integer value when it is the cast of
an integer. The boundary procedure below is exact over integer
values: its samples sit at k-1, k and k+1 around each cut k,
which represent every integer's side of the cut. A fractional
value strictly between two integers has no representative in
that list, so the theorems state the integer scope directly
instead of claiming every rational world. -/
def IsInt (q : Rat) : Prop := ∃ n : Int, q = n

/-- A world is an integer world when every value it assigns is
an integer value. Boolean assignments are unrestricted. -/
def IsIntWorld (w : World) : Prop := ∀ v, IsInt (w.vals v)

/-- Two inputs lie on the same side of a cut, including equality. -/
def Same (x y k : Rat) : Prop := (x < k ↔ y < k) ∧ (x > k ↔ y > k)

/-- The samples around each cut are built from integer casts of
the cut's numerator, not from rational subtraction and addition.
Rational arithmetic normalizes through `Nat.gcd`, which the Lean
kernel cannot reduce, so a grid built with `k-1` and `k+1` could
be evaluated by compiled code but never by the kernel itself,
and the `rfl` examples below would fail. For an integer cut the
cast of `k.num - 1` is the same value as `k - 1`. -/
def samples (ks : List Rat) : List Rat :=
  0 :: ks.flatMap (fun k => [((k.num - 1 : Int) : Rat), k,
    ((k.num + 1 : Int) : Rat)])

private theorem isInt_of_den_eq_one {q : Rat} (h : q.den = 1) :
    IsInt q := by
  refine ⟨q.num, ?_⟩
  rw [Rat.eq_iff_mul_eq_mul]
  simp [h]

private theorem same_cast {a b k : Int} :
    Same (a : Rat) (b : Rat) (k : Rat) ↔
    (a < k ↔ b < k) ∧ (a > k ↔ b > k) := by
  unfold Same
  simp only [Rat.intCast_lt_intCast]

private theorem cast_min (a b : Int) :
    ((min a b : Int) : Rat) = min (a : Rat) (b : Rat) := by
  by_cases h : a ≤ b
  · have h2 : (a : Rat) ≤ (b : Rat) := Rat.intCast_le_intCast.mpr h
    simp only [min, h, h2, ite_true]
  · have h2 : ¬ (a : Rat) ≤ (b : Rat) :=
      fun hh => h (Rat.intCast_le_intCast.mp hh)
    simp only [min, h, h2, ite_false]

private theorem cast_max (a b : Int) :
    ((max a b : Int) : Rat) = max (a : Rat) (b : Rat) := by
  by_cases h : a ≤ b
  · have h2 : (a : Rat) ≤ (b : Rat) := Rat.intCast_le_intCast.mpr h
    simp only [max, h, h2, ite_true]
  · have h2 : ¬ (a : Rat) ≤ (b : Rat) :=
      fun hh => h (Rat.intCast_le_intCast.mp hh)
    simp only [max, h, h2, ite_false]

/-- If the existing representative disagrees on a new threshold, move
towards x to the nearest point on x's side. No old cut is crossed. -/
theorem covered (ks : List Rat) (a : Int) :
    (∀ k ∈ ks, IsInt k) →
    ∃ y ∈ samples ks, IsInt y ∧ ∀ k ∈ ks, Same (a : Rat) y k := by
  induction ks with
  | nil =>
    intro _
    exact ⟨0, by simp [samples], ⟨0, rfl⟩, by simp⟩
  | cons n ks ih =>
    intro hks
    obtain ⟨y, hy, hyint, hold⟩ :=
      ih (fun k hk => hks k (List.mem_cons_of_mem n hk))
    obtain ⟨j, rfl⟩ := hyint
    obtain ⟨m, rfl⟩ := hks n List.mem_cons_self
    have hzi : (if a < m then min j (m - 1)
        else if a > m then max j (m + 1) else m) = j ∨
        (if a < m then min j (m - 1)
        else if a > m then max j (m + 1) else m) = m - 1 ∨
        (if a < m then min j (m - 1)
        else if a > m then max j (m + 1) else m) = m ∨
        (if a < m then min j (m - 1)
        else if a > m then max j (m + 1) else m) = m + 1 := by
      by_cases h1 : a < m
      · rw [if_pos h1]
        omega
      · by_cases h2 : a > m
        · rw [if_neg h1, if_pos h2]
          omega
        · rw [if_neg h1, if_neg h2]
          omega
    refine ⟨((if a < m then min j (m - 1)
      else if a > m then max j (m + 1) else m : Int) : Rat),
      ?_, ⟨_, rfl⟩, ?_⟩
    · rcases hzi with h | h | h | h
      · rw [h]
        simp only [samples, List.flatMap_cons, List.mem_cons,
          List.mem_append] at hy ⊢
        rcases hy with h0 | h0
        · exact Or.inl h0
        · exact Or.inr (Or.inr h0)
      · rw [h]
        simp [samples, Rat.num_intCast]
      · rw [h]
        simp [samples]
      · rw [h]
        simp [samples, Rat.num_intCast]
    · intro k hk
      rcases List.mem_cons.mp hk with rfl | hk
      · rw [same_cast]
        split
        · omega
        · split
          · omega
          · omega
      · obtain ⟨t, rfl⟩ := hks k (List.mem_cons_of_mem _ hk)
        have hp := hold _ hk
        rw [same_cast] at hp
        rw [same_cast]
        split
        · omega
        · split
          · omega
          · omega

/-- Reject arithmetic comparisons between terms. Their boundaries can move.
A variable-against-constant comparison is supported only when the
constant is an integer value: the samples around a cut represent
integers, and a fractional cut would need other samples. -/
def supported : Expr → Bool
  | .cmp _ _ k => k.den == 1
  | .cmpT .. => false
  | .and a b | .or a b | .unless a b => supported a && supported b
  | .branch a b c => supported a && supported b && supported c
  | .not a | .modal _ a => supported a
  | _ => true

/-- Zero is a harmless dummy cut for boolean variables. -/
def deps : Expr → List (String × Rat)
  | .cmp v _ k => [(v,k)]
  | .var v => [(v,0)]
  | .and a b | .or a b | .unless a b => deps a ++ deps b
  | .branch a b c => deps a ++ deps b ++ deps c
  | .not a | .modal _ a => deps a
  | _ => []

private theorem isInt_of_supported {e : Expr} (hs : supported e = true) :
    ∀ d ∈ deps e, IsInt d.2 := by
  induction e with
  | cmp v op k =>
    intro d hd
    simp only [deps, List.mem_singleton] at hd
    rw [hd]
    exact isInt_of_den_eq_one (by simpa [supported] using hs)
  | cmpT => simp [supported] at hs
  | var v =>
    intro d hd
    simp only [deps, List.mem_singleton] at hd
    rw [hd]
    exact ⟨0, rfl⟩
  | const => intro d hd; simp [deps] at hd
  | and a b iha ihb =>
    simp only [supported, Bool.and_eq_true] at hs
    intro d hd
    simp only [deps, List.mem_append] at hd
    cases hd with
    | inl h => exact iha hs.1 d h
    | inr h => exact ihb hs.2 d h
  | or a b iha ihb =>
    simp only [supported, Bool.and_eq_true] at hs
    intro d hd
    simp only [deps, List.mem_append] at hd
    cases hd with
    | inl h => exact iha hs.1 d h
    | inr h => exact ihb hs.2 d h
  | «unless» a b iha ihb =>
    simp only [supported, Bool.and_eq_true] at hs
    intro d hd
    simp only [deps, List.mem_append] at hd
    cases hd with
    | inl h => exact iha hs.1 d h
    | inr h => exact ihb hs.2 d h
  | branch g o r ihg iho ihr =>
    simp only [supported, Bool.and_eq_true] at hs
    intro d hd
    simp only [deps, List.mem_append] at hd
    cases hd with
    | inl h =>
      cases h with
      | inl h => exact ihg hs.1.1 d h
      | inr h => exact iho hs.1.2 d h
    | inr h => exact ihr hs.2 d h
  | not a ih =>
    intro d hd
    exact ih hs d hd
  | modal m a ih =>
    intro d hd
    exact ih hs d hd

def Matches (w u : World) (d : String × Rat) : Prop :=
  Same (w.vals d.1) (u.vals d.1) d.2 ∧ w.bools d.1 = u.bools d.1

private theorem apply_eq_of_same (op : CmpOp) {x y k : Rat}
    (h : Same x y k) : op.apply x k = op.apply y k := by
  obtain ⟨h1, h2⟩ := h
  have hle : (x ≤ k ↔ y ≤ k) := by grind
  have hge : (k ≤ x ↔ k ≤ y) := by grind
  have heq : (x = k ↔ y = k) := by grind
  have hbeq : (x == k) = (y == k) := by
    rw [Bool.eq_iff_iff, beq_iff_eq, beq_iff_eq]
    exact heq
  cases op <;> simp only [CmpOp.apply, bne, h1, h2, hle, hge, heq,
    hbeq]

theorem stable (e : Expr) (w u : World) (hs : supported e = true)
    (h : ∀ d ∈ deps e, Matches w u d) : eval e w = eval e u := by
  induction e with
  | cmp v op k =>
    have hp := (h (v,k) (by simp [deps])).1
    exact apply_eq_of_same op hp
  | var v => exact (h (v,0) (by simp [deps])).2
  | cmpT => simp [supported] at hs
  | const => rfl
  | _ =>
    simp only [supported, Bool.and_eq_true] at hs
    simp only [deps, List.mem_append] at h
    simp only [eval]
    grind

def setAt (w : World) (v : String) (z : Rat) (b : Bool) : World :=
  ⟨fun i => if i = v then z else w.vals i,
   fun i => if i = v then b else w.bools i⟩

def grid (ks : List Rat) : List String → List World
  | [] => [default]
  | v :: vs => (grid ks vs).flatMap fun w =>
      (samples ks).flatMap fun z => [setAt w v z true, setAt w v z false]

theorem represents (ks : List Rat) (hks : ∀ k ∈ ks, IsInt k)
    (vs : List String) (w : World) :
    (∀ v ∈ vs, IsInt (w.vals v)) →
    ∃ u ∈ grid ks vs, ∀ v ∈ vs, ∀ k ∈ ks, Matches w u (v, k) := by
  induction vs with
  | nil =>
    intro _
    exact ⟨default, by simp [grid], by simp⟩
  | cons v vs ih =>
    intro hw
    obtain ⟨u, hu, h⟩ := ih (fun x hx => hw x (List.mem_cons_of_mem v hx))
    obtain ⟨a, ha⟩ := hw v List.mem_cons_self
    obtain ⟨z, hz, -, hs⟩ := covered ks a hks
    refine ⟨setAt u v z (w.bools v), ?_, ?_⟩
    · rw [grid]
      apply List.mem_flatMap.mpr
      refine ⟨u, hu, List.mem_flatMap.mpr ⟨z, hz, ?_⟩⟩
      cases hb : w.bools v <;> simp [hb]
    · intro i hi k hk
      by_cases he : i = v
      · subst i
        constructor
        · have hvv : (setAt u v z (w.bools v)).vals v = z := if_pos rfl
          rw [hvv, ha]
          exact hs k hk
        · have hbb : (setAt u v z (w.bools v)).bools v = w.bools v :=
            if_pos rfl
          rw [hbb]
      · have hp := h i ((List.mem_cons.mp hi).resolve_left he) k hk
        simpa [Matches, setAt, he] using hp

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

private theorem unique_mem [DecidableEq α] {x : α} {xs : List α} :
    x ∈ unique xs → x ∈ xs := by
  induction xs with
  | nil => simp [unique]
  | cons y ys ih =>
    intro h
    rw [unique] at h
    split at h
    · exact List.mem_cons_of_mem y (ih h)
    · cases List.mem_cons.mp h with
      | inl h => cases h; exact List.mem_cons_self
      | inr h => exact List.mem_cons_of_mem y (ih h)

/-- All cuts and all variables, including those in the assumptions. -/
def casesFor (es : List Expr) : List World :=
  let ds := es.flatMap deps
  grid (unique (ds.map Prod.snd)) (unique (ds.map Prod.fst))

theorem representative (es : List Expr) (ok : es.all supported = true)
    (w : World)
    (hw : ∀ v ∈ (es.flatMap deps).map Prod.fst, IsInt (w.vals v)) :
    ∃ u ∈ casesFor es, ∀ e ∈ es, eval e w = eval e u := by
  let ds := es.flatMap deps
  have hks : ∀ k ∈ unique (ds.map Prod.snd), IsInt k := by
    intro k hk
    have hk2 : k ∈ ds.map Prod.snd := unique_mem hk
    obtain ⟨d, hd, hdk⟩ := List.mem_map.mp hk2
    obtain ⟨e, he, hde⟩ := List.mem_flatMap.mp hd
    have hdi := isInt_of_supported (List.all_eq_true.mp ok e he) d hde
    rwa [hdk] at hdi
  obtain ⟨u, hu, h⟩ := represents _ hks _ w (fun v hv => hw v (unique_mem hv))
  refine ⟨u, hu, ?_⟩
  intro e he
  apply stable e w u (List.all_eq_true.mp ok e he)
  intro d hd
  have hm : d ∈ ds := List.mem_flatMap.mpr ⟨e, he, hd⟩
  exact h d.1 (keep (List.mem_map_of_mem (f := Prod.fst) hm))
    d.2 (keep (List.mem_map_of_mem (f := Prod.snd) hm))

private theorem isInt_samples {ks : List Rat} (hks : ∀ k ∈ ks, IsInt k)
    {z : Rat} (hz : z ∈ samples ks) : IsInt z := by
  simp only [samples, List.mem_cons, List.mem_flatMap, List.mem_cons]
    at hz
  rcases hz with rfl | ⟨k, hk, rfl | rfl | rfl | h⟩
  · exact ⟨0, rfl⟩
  · exact ⟨k.num - 1, rfl⟩
  · exact hks _ hk
  · exact ⟨k.num + 1, rfl⟩
  · simp at h

private theorem isIntWorld_grid {ks : List Rat}
    (hks : ∀ k ∈ ks, IsInt k) (vs : List String) :
    ∀ {u : World}, u ∈ grid ks vs → IsIntWorld u := by
  induction vs with
  | nil =>
    intro u hu
    simp only [grid, List.mem_singleton] at hu
    subst hu
    intro v
    exact ⟨0, rfl⟩
  | cons v vs ih =>
    intro u hu
    rw [grid] at hu
    obtain ⟨w, hw, h2⟩ := List.mem_flatMap.mp hu
    obtain ⟨z, hz, h3⟩ := List.mem_flatMap.mp h2
    have hwint : IsIntWorld w := ih hw
    have hzint : IsInt z := isInt_samples hks hz
    cases List.mem_cons.mp h3 with
    | inl h =>
      rw [h]
      intro x
      by_cases he : x = v
      · subst he
        have hvv : (setAt w x z true).vals x = z := if_pos rfl
        rw [hvv]
        exact hzint
      · have hvv : (setAt w v z true).vals x = w.vals x := if_neg he
        rw [hvv]
        exact hwint x
    | inr h =>
      cases List.mem_cons.mp h with
      | inl h =>
        rw [h]
        intro x
        by_cases he : x = v
        · subst he
          have hvv : (setAt w x z false).vals x = z := if_pos rfl
          rw [hvv]
          exact hzint
        · have hvv : (setAt w v z false).vals x = w.vals x := if_neg he
          rw [hvv]
          exact hwint x
      | inr h => simp at h

private theorem isIntWorld_casesFor (es : List Expr)
    (ok : es.all supported = true) :
    ∀ u ∈ casesFor es, IsIntWorld u := by
  intro u hu
  have hks : ∀ k ∈ unique ((es.flatMap deps).map Prod.snd), IsInt k := by
    intro k hk
    have hk2 : k ∈ (es.flatMap deps).map Prod.snd := unique_mem hk
    obtain ⟨d, hd, hdk⟩ := List.mem_map.mp hk2
    obtain ⟨e, he, hde⟩ := List.mem_flatMap.mp hd
    have hdi := isInt_of_supported (List.all_eq_true.mp ok e he) d hde
    rwa [hdk] at hdi
  exact isIntWorld_grid hks _ hu

/-- Finite execution, but a statement about ALL integer and boolean worlds. -/
theorem unbounded_iff (r c : Expr) (a : List Expr)
    (ok : (r :: c :: a).all supported = true) :
    checkEquiv r c (casesFor (r :: c :: a)) a = .verified ↔
    (∃ w, IsIntWorld w ∧ admissible a w = true) ∧
    (splitModal r).1 = (splitModal c).1 ∧
    skeletonKey (splitModal r).2 = skeletonKey (splitModal c).2 ∧
    ∀ w, IsIntWorld w → admissible a w = true → eval r w = eval c w := by
  have transfer : ∀ w, IsIntWorld w → ∃ u ∈ casesFor (r :: c :: a),
      admissible a w = admissible a u ∧ eval r w = eval r u ∧
      eval c w = eval c u := by
    intro w hw
    obtain ⟨u, hu, h⟩ := representative _ ok w (fun v _ => hw v)
    refine ⟨u, hu, ?_, h r (by simp), h c (by simp)⟩
    apply Bool.eq_iff_iff.mpr
    simp only [admissible, List.all_eq_true]
    constructor <;> intro hall e he
    · rw [← h e (by simp [he])]
      exact hall e he
    · rw [h e (by simp [he])]
      exact hall e he
  rw [verified_iff]
  constructor
  · rintro ⟨⟨w,hw,ha⟩,hm,hsk,he⟩
    refine ⟨⟨w, isIntWorld_casesFor _ ok w hw, ha⟩, hm, hsk, ?_⟩
    intro x hx hxa
    obtain ⟨u, hu, h1, h2, h3⟩ := transfer x hx
    rw [h2, h3]
    exact he u hu (h1.symm.trans hxa)
  · rintro ⟨⟨w,hw,ha⟩,hm,hsk,he⟩
    obtain ⟨u, hu, h1, _, _⟩ := transfer w hw
    refine ⟨⟨u, hu, h1.symm.trans ha⟩, hm, hsk, ?_⟩
    intro x hx hxa
    exact he x (isIntWorld_casesFor _ ok x hx) hxa

/-- A modal tag is allowed only at the outermost level of a reading. -/
def bare : Expr → Bool
  | .modal .. => false
  | .and a b | .or a b | .unless a b => bare a && bare b
  | .branch a b c => bare a && bare b && bare c
  | .not a => bare a
  | _ => true

private theorem modalNodes_of_bare {e : Expr} (h : bare e = true) :
    modalNodes e = [] := by
  induction e with
  | cmp => rfl
  | cmpT => rfl
  | var => rfl
  | const => rfl
  | and a b iha ihb =>
    simp only [bare, Bool.and_eq_true] at h
    simp [modalNodes, iha h.1, ihb h.2]
  | or a b iha ihb =>
    simp only [bare, Bool.and_eq_true] at h
    simp [modalNodes, iha h.1, ihb h.2]
  | «unless» a b iha ihb =>
    simp only [bare, Bool.and_eq_true] at h
    simp [modalNodes, iha h.1, ihb h.2]
  | branch g o r ihg iho ihr =>
    simp only [bare, Bool.and_eq_true] at h
    simp [modalNodes, ihg h.1.1, iho h.1.2, ihr h.2]
  | not a ih =>
    simp only [bare] at h
    simp [modalNodes, ih h]
  | modal m e => simp [bare] at h

private theorem skeletonKey_of_bare {e : Expr} (h : bare e = true) :
    skeletonKey e = [] := by
  unfold skeletonKey
  rw [modalNodes_of_bare h]
  rfl

def eligible (r c : Expr) (a : List Expr) : Bool :=
  (r :: c :: a).all supported && bare (splitModal r).2 &&
    bare (splitModal c).2 && a.all bare

/-- none denotes a refusal, distinct from inconsistent premises. -/
def checkAll (r c : Expr) (a : List Expr) : Option Verdict :=
  if eligible r c a then some (checkEquiv r c (casesFor (r :: c :: a)) a)
  else none

theorem checkAll_verified_iff (r c : Expr) (a : List Expr) :
    checkAll r c a = some .verified ↔
    eligible r c a = true ∧ (∃ w, IsIntWorld w ∧ admissible a w = true) ∧
    (splitModal r).1 = (splitModal c).1 ∧
    ∀ w, IsIntWorld w → admissible a w = true → eval r w = eval c w := by
  unfold checkAll
  split
  · next h =>
      have ok := h
      simp only [eligible, Bool.and_eq_true] at ok
      simp only [Option.some.injEq, h, true_and]
      have hsk : skeletonKey (splitModal r).2 =
          skeletonKey (splitModal c).2 := by
        rw [skeletonKey_of_bare ok.1.1.2, skeletonKey_of_bare ok.1.2]
      rw [unbounded_iff r c a ok.1.1.1]
      constructor
      · rintro ⟨h1, h2, -, h4⟩
        exact ⟨h1, h2, h4⟩
      · rintro ⟨h1, h2, h4⟩
        exact ⟨h1, h2, hsk, h4⟩
  · next h => simp [h]

theorem checkAll_refuted_valid (r c : Expr) (a : List Expr) (w : World)
    (h : checkAll r c a = some (.refuted w)) :
    admissible a w = true ∧
    ((splitModal r).1 ≠ (splitModal c).1 ∨ eval r w ≠ eval c w) := by
  unfold checkAll at h
  split at h
  · next hel =>
      obtain ⟨-, hadm, hd⟩ := refuted_valid r c _ a w (Option.some.inj h)
      refine ⟨hadm, ?_⟩
      rcases hd with h1 | h2 | h3
      · exact Or.inl h1
      · have hb1 : bare (splitModal r).2 = true := by
          simp only [eligible, Bool.and_eq_true] at hel
          exact hel.1.1.2
        have hb2 : bare (splitModal c).2 = true := by
          simp only [eligible, Bool.and_eq_true] at hel
          exact hel.1.2
        rw [skeletonKey_of_bare hb1, skeletonKey_of_bare hb2] at h2
        exact False.elim (h2 rfl)
      · exact Or.inr h3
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

private def witnessAge : Option Verdict → Option Rat
  | some (.refuted w) => some (w.vals "age")
  | _ => none

example : witnessAge (checkAll ageRule tooStrict []) = some 18 := by rfl

example : witnessAge (checkAll (.modal .permission ageRule)
    (.modal .obligation ageRule) [.cmp "age" .eq 1000000]) = some 1000000 := by rfl

#print axioms checkAll_verified_iff
#print axioms checkAll_refuted_valid

end Boundary

/-
Prototype: typed SIR layer on top of the (Rat-generalized) kernel model.
-/

/-- Value types of the typed translation language. -/
inductive Ty where
  | nat | int | rat | bool
deriving DecidableEq, Repr

/-- The Lean type of values at each SIR type. -/
@[reducible]
def Ty.Val : Ty → Type
  | .nat => Nat
  | .int => Int
  | .rat => Rat
  | .bool => Bool

/-- Typed arithmetic and value terms. The index is the value type,
so a Nat term cannot be added to a Rat term without an explicit
coercion constructor, and no division or modulo constructor
exists: those operations are unrepresentable in this language. -/
inductive TTerm : Ty → Type where
  | varN (name : String) : TTerm .nat
  | varZ (name : String) : TTerm .int
  | varQ (name : String) : TTerm .rat
  | varB (name : String) : TTerm .bool
  | constN (n : Nat) : TTerm .nat
  | constZ (n : Int) : TTerm .int
  | constQ (q : Rat) : TTerm .rat
  | constB (b : Bool) : TTerm .bool
  | addN (a b : TTerm .nat) : TTerm .nat
  | subN (a b : TTerm .nat) : TTerm .nat
  | mulN (a b : TTerm .nat) : TTerm .nat
  | minN (a b : TTerm .nat) : TTerm .nat
  | maxN (a b : TTerm .nat) : TTerm .nat
  | addZ (a b : TTerm .int) : TTerm .int
  | subZ (a b : TTerm .int) : TTerm .int
  | mulZ (a b : TTerm .int) : TTerm .int
  | minZ (a b : TTerm .int) : TTerm .int
  | maxZ (a b : TTerm .int) : TTerm .int
  | negZ (a : TTerm .int) : TTerm .int
  | addQ (a b : TTerm .rat) : TTerm .rat
  | subQ (a b : TTerm .rat) : TTerm .rat
  | mulQ (a b : TTerm .rat) : TTerm .rat
  | minQ (a b : TTerm .rat) : TTerm .rat
  | maxQ (a b : TTerm .rat) : TTerm .rat
  | negQ (a : TTerm .rat) : TTerm .rat
  | coeNZ (a : TTerm .nat) : TTerm .int
  | coeNQ (a : TTerm .nat) : TTerm .rat
  | coeZQ (a : TTerm .int) : TTerm .rat
  | notB (a : TTerm .bool) : TTerm .bool
  | andB (a b : TTerm .bool) : TTerm .bool
  | orB (a b : TTerm .bool) : TTerm .bool

/-- A typed world: one assignment function per value type.
A name has one declared type in any well-formed use, so it is
read from exactly one assignment; the other assignments give
it their zero value. -/
structure TWorld where
  nats : String → Nat
  ints : String → Int
  rats : String → Rat
  bools : String → Bool

/-- The executable semantics of typed terms. Nat subtraction is
Lean's own Nat subtraction, which saturates at zero: the typed
language cannot state the signed reading of a Nat subtraction
without an explicit coercion, and a coercion states it openly. -/
def TEval : {t : Ty} → TTerm t → TWorld → Ty.Val t
  | _, .varN n, w => w.nats n
  | _, .varZ n, w => w.ints n
  | _, .varQ n, w => w.rats n
  | _, .varB n, w => w.bools n
  | _, .constN n, _ => n
  | _, .constZ n, _ => n
  | _, .constQ q, _ => q
  | _, .constB b, _ => b
  | _, .addN a b, w => TEval a w + TEval b w
  | _, .subN a b, w => TEval a w - TEval b w
  | _, .mulN a b, w => TEval a w * TEval b w
  | _, .minN a b, w => min (TEval a w) (TEval b w)
  | _, .maxN a b, w => max (TEval a w) (TEval b w)
  | _, .addZ a b, w => TEval a w + TEval b w
  | _, .subZ a b, w => TEval a w - TEval b w
  | _, .mulZ a b, w => TEval a w * TEval b w
  | _, .minZ a b, w => min (TEval a w) (TEval b w)
  | _, .maxZ a b, w => max (TEval a w) (TEval b w)
  | _, .negZ a, w => - TEval a w
  | _, .addQ a b, w => TEval a w + TEval b w
  | _, .subQ a b, w => TEval a w - TEval b w
  | _, .mulQ a b, w => TEval a w * TEval b w
  | _, .minQ a b, w => min (TEval a w) (TEval b w)
  | _, .maxQ a b, w => max (TEval a w) (TEval b w)
  | _, .negQ a, w => - TEval a w
  | _, .coeNZ a, w => (TEval a w : Int)
  | _, .coeNQ a, w => (TEval a w : Rat)
  | _, .coeZQ a, w => (TEval a w : Rat)
  | _, .notB a, w => !(TEval a w)
  | _, .andB a b, w => TEval a w && TEval b w
  | _, .orB a b, w => TEval a w || TEval b w

/-- Comparison at the Nat type itself. -/
def CmpOp.applyN : CmpOp → Nat → Nat → Bool
  | .lt, a, b => a < b
  | .le, a, b => a ≤ b
  | .eq, a, b => a == b
  | .ne, a, b => !(a == b)
  | .gt, a, b => a > b
  | .ge, a, b => a ≥ b

/-- Comparison at the Int type itself. -/
def CmpOp.applyZ : CmpOp → Int → Int → Bool
  | .lt, a, b => a < b
  | .le, a, b => a ≤ b
  | .eq, a, b => a == b
  | .ne, a, b => !(a == b)
  | .gt, a, b => a > b
  | .ge, a, b => a ≥ b

/-- The Nat comparison and the rational comparison agree on
natural numbers, through the Nat to Rat cast. -/
theorem CmpOp.applyN_eq_apply (op : CmpOp) (a b : Nat) :
    op.applyN a b = op.apply (a : Rat) (b : Rat) := by
  cases op with
  | eq =>
      simp only [CmpOp.apply, CmpOp.applyN]
      rw [Bool.eq_iff_iff, beq_iff_eq, beq_iff_eq, Rat.natCast_inj]
  | ne =>
      simp only [CmpOp.apply, CmpOp.applyN]
      cases h1 : (a == b) <;> cases h2 : ((a : Rat) == (b : Rat)) <;>
        simp_all [beq_iff_eq, Rat.natCast_inj]
  | _ =>
      simp [CmpOp.apply, CmpOp.applyN,
        Rat.natCast_le_natCast, Rat.natCast_lt_natCast]

/-- The Int comparison and the rational comparison agree on
integers, through the Int to Rat cast. -/
theorem CmpOp.applyZ_eq_apply (op : CmpOp) (a b : Int) :
    op.applyZ a b = op.apply (a : Rat) (b : Rat) := by
  cases op with
  | eq =>
      simp only [CmpOp.apply, CmpOp.applyZ]
      rw [Bool.eq_iff_iff, beq_iff_eq, beq_iff_eq, Rat.intCast_inj]
  | ne =>
      simp only [CmpOp.apply, CmpOp.applyZ]
      cases h1 : (a == b) <;> cases h2 : ((a : Rat) == (b : Rat)) <;>
        simp_all [beq_iff_eq, Rat.intCast_inj]
  | _ =>
      simp [CmpOp.apply, CmpOp.applyZ,
        Rat.intCast_le_intCast, Rat.intCast_lt_intCast]

/-- Typed SIR propositions: the translation target language. -/
inductive SIRP where
  | cmpN (op : CmpOp) (a b : TTerm .nat) : SIRP
  | cmpZ (op : CmpOp) (a b : TTerm .int) : SIRP
  | cmpQ (op : CmpOp) (a b : TTerm .rat) : SIRP
  | eqB (a b : TTerm .bool) : SIRP
  | neB (a b : TTerm .bool) : SIRP
  | bvar (name : String) : SIRP
  | const (b : Bool) : SIRP
  | and (a b : SIRP) : SIRP
  | or (a b : SIRP) : SIRP
  | not (a : SIRP) : SIRP
  | imp (a b : SIRP) : SIRP
  | iff (a b : SIRP) : SIRP
  | ite (c a b : SIRP) : SIRP
  | boundedForall (name : String) (bound : Nat) (body : SIRP) : SIRP
  | branch (guard outcome rest : SIRP) : SIRP
  | unless (base exception : SIRP) : SIRP
  | modal (mode : Mode) (inner : SIRP) : SIRP

def TWorld.setN (w : TWorld) (name : String) (v : Nat) : TWorld :=
  { w with nats := fun s => if s = name then v else w.nats s }

def evalP : SIRP → TWorld → Bool
  | .cmpN op a b, w => op.applyN (TEval a w) (TEval b w)
  | .cmpZ op a b, w => op.applyZ (TEval a w) (TEval b w)
  | .cmpQ op a b, w => op.apply (TEval a w) (TEval b w)
  | .eqB a b, w => TEval a w == TEval b w
  | .neB a b, w => !(TEval a w == TEval b w)
  | .bvar n, w => w.bools n
  | .const b, _ => b
  | .and a b, w => evalP a w && evalP b w
  | .or a b, w => evalP a w || evalP b w
  | .not a, w => !(evalP a w)
  | .imp a b, w => !(evalP a w) || evalP b w
  | .iff a b, w => evalP a w == evalP b w
  | .ite c a b, w => if evalP c w then evalP a w else evalP b w
  | .boundedForall n bound body, w =>
      (List.range bound).all (fun v => evalP body (w.setN n v))
  | .branch g o rest, w => if evalP g w then evalP o w else evalP rest w
  | .unless base exception, w =>
      if evalP exception w then true else evalP base w
  | .modal _ inner, w => evalP inner w


/-- The typed term that reads the same value as a kernel term.
Kernel terms are rational terms, so the translation lands in
the rational fragment of the typed language. -/
def ofTerm : Term → TTerm .rat
  | .var v => .varQ v
  | .const q => .constQ q
  | .add a b => .addQ (ofTerm a) (ofTerm b)
  | .sub a b => .subQ (ofTerm a) (ofTerm b)
  | .mul a b => .mulQ (ofTerm a) (ofTerm b)
  | .min a b => .minQ (ofTerm a) (ofTerm b)
  | .max a b => .maxQ (ofTerm a) (ofTerm b)

/-- The typed proposition that reads the same value as a kernel
expression. -/
def ofExpr : Expr → SIRP
  | .cmp v op n => .cmpQ op (.varQ v) (.constQ n)
  | .cmpT a b op => .cmpQ op (ofTerm a) (ofTerm b)
  | .var v => .bvar v
  | .const b => .const b
  | .and a b => .and (ofExpr a) (ofExpr b)
  | .or a b => .or (ofExpr a) (ofExpr b)
  | .not a => .not (ofExpr a)
  | .unless a b => .unless (ofExpr a) (ofExpr b)
  | .branch g o r => .branch (ofExpr g) (ofExpr o) (ofExpr r)
  | .modal m e => .modal m (ofExpr e)

/-- The typed world that agrees with a kernel world on every
variable the kernel can read. Kernel expressions read rational
and boolean variables only, so the Nat and Int assignments are
the zero assignments. -/
def tWorldOf (w : World) : TWorld where
  nats := fun _ => 0
  ints := fun _ => 0
  rats := w.vals
  bools := w.bools

/-- The typed evaluator computes the kernel term value of the
translated term, in the corresponding world. -/
theorem TEval_ofTerm (t : Term) (w : World) :
    TEval (ofTerm t) (tWorldOf w) = Term.eval t w := by
  induction t with
  | var v => rfl
  | const q => rfl
  | add a b ih1 ih2 => simp [ofTerm, TEval, Term.eval, ih1, ih2]
  | sub a b ih1 ih2 => simp [ofTerm, TEval, Term.eval, ih1, ih2]
  | mul a b ih1 ih2 => simp [ofTerm, TEval, Term.eval, ih1, ih2]
  | min a b ih1 ih2 => simp only [ofTerm, TEval, Term.eval, ih1, ih2]; rfl
  | max a b ih1 ih2 => simp only [ofTerm, TEval, Term.eval, ih1, ih2]; rfl

/-- The typed evaluator computes the kernel value of the
translated expression, in the corresponding world. This binds
the typed language to the kernel model that carries the
soundness theorems: on the shared fragment the two evaluators
cannot drift apart. -/
theorem evalP_ofExpr (e : Expr) (w : World) :
    evalP (ofExpr e) (tWorldOf w) = eval e w := by
  induction e with
  | cmp v op n => rfl
  | cmpT a b op => simp [ofExpr, evalP, TEval_ofTerm, eval]
  | var v => rfl
  | const b => rfl
  | and a b ih1 ih2 => simp [ofExpr, evalP, eval, ih1, ih2]
  | or a b ih1 ih2 => simp [ofExpr, evalP, eval, ih1, ih2]
  | not a ih => simp [ofExpr, evalP, eval, ih]
  | «unless» a b ih1 ih2 => simp [ofExpr, evalP, eval, ih1, ih2]
  | branch g o r ih1 ih2 ih3 => simp [ofExpr, evalP, eval, ih1, ih2, ih3]
  | modal m e ih => simp [ofExpr, evalP, eval, ih]

end Semantica
