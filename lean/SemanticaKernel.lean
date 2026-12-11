/-
SemanticaKernel.lean

A Lean 4 model of Semantica's kernel decision procedure, with the
core soundness theorems proved inside Lean's own kernel.

Scope, stated plainly: this models the decision procedure of the
Python kernel (semantica/kernel.py) over the SIR fragment:
comparisons of integer variables against constants, boolean
variables, constants, and/or/not, the `unless` suspension form,
prioritized decision lists (modelled as right-nested `branch`
chains, which is exactly the Python flat list in nesting order),
and deontic modality (obligation, permission, prohibition, or a
bare claim). The procedure is decided by exhaustive enumeration
over an explicit list of worlds under explicit assumptions.

It does not model the Python code itself, the grounding layer, or
certificates. What it proves is that the *decision procedure's
design* is sound: a VERIFIED verdict means agreement on every
admissible world, a REFUTED verdict carries a genuine
counterexample (a distinguishing world, or an admissible world
where the two claims carry different deontic force), and an
INCONSISTENT verdict means the assumptions admit no world.

The Python kernel and this model are kept in correspondence by
the shared test vectors in tests/test_lean_kernel.py.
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

/-- The modelled SIR fragment. A decision list is a right-nested
chain of `branch guard outcome rest`, ending in a default
expression: the first guard that holds decides. -/
inductive Expr where
  | cmp (var : String) (op : CmpOp) (value : Int)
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

def eval : Expr → World → Bool
  | .cmp v op n, w => op.apply (w.ints v) n
  | .var name, w => w.bools name
  | .const b, _ => b
  | .and a b, w => eval a w && eval b w
  | .or a b, w => eval a w || eval b w
  | .not a, w => !(eval a w)
  | .unless base exception, w => if eval exception w then true else eval base w
  | .branch guard outcome rest, w =>
      if eval guard w then eval outcome w else eval rest w
  | .modal _ inner, w => eval inner w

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

end Semantica
