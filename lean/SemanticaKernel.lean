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
