/-
SemanticaKernel.lean

A Lean 4 model of Semantica's kernel decision procedure, with the
core soundness theorems proved inside Lean's own kernel.

Scope, stated plainly: this models the propositional core of the
Python kernel (semantica/kernel.py): comparisons of integer
variables against constants, boolean variables, constants,
and/or/not, and the `unless` suspension form, decided by
exhaustive enumeration over an explicit list of worlds under
explicit assumptions. It does not model the Python code itself,
the grounding layer, modality, or certificates. What it proves is
that the *decision procedure's design* is sound: a VERIFIED
verdict from this procedure means agreement on every admissible
world, a REFUTED verdict carries a genuine counterexample, and an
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

/-- The modelled fragment of SIR. -/
inductive Expr where
  | cmp (var : String) (op : CmpOp) (value : Int)
  | var (name : String)
  | const (b : Bool)
  | and (a b : Expr)
  | or (a b : Expr)
  | not (a : Expr)
  | unless (base exception : Expr)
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
admissible set is INCONSISTENT, a distinguishing admissible world
is a counterexample, otherwise the expressions agree everywhere
admissible. -/
def checkEquiv (ref cand : Expr) (worlds : List World) (asm : List Expr) :
    Verdict :=
  if (admWorlds worlds asm).isEmpty then .inconsistent
  else if (diffWorlds ref cand worlds asm).isEmpty then .verified
  else .refuted (diffWorlds ref cand worlds asm).head!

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

/-- Soundness: VERIFIED means the candidate and the reference agree
on every admissible world in the declared domain. -/
theorem verified_sound (ref cand : Expr) (worlds : List World) (asm : List Expr)
    (h : checkEquiv ref cand worlds asm = .verified) :
    ∀ w ∈ worlds, admissible asm w = true → eval ref w = eval cand w := by
  intro w hw hadm
  by_cases hne : eval ref w = eval cand w
  · exact hne
  · exfalso
    have hmem : w ∈ diffWorlds ref cand worlds asm :=
      mem_diff.mpr ⟨⟨hw, hadm⟩, hne⟩
    have hadm_mem : w ∈ admWorlds worlds asm := mem_adm.mpr ⟨hw, hadm⟩
    have hane : (admWorlds worlds asm).isEmpty = false := by
      cases h2 : (admWorlds worlds asm).isEmpty with
      | false => rfl
      | true =>
        rw [List.isEmpty_iff] at h2
        rw [h2] at hadm_mem
        simp at hadm_mem
    have hdne : (diffWorlds ref cand worlds asm).isEmpty = false := by
      cases h2 : (diffWorlds ref cand worlds asm).isEmpty with
      | false => rfl
      | true =>
        rw [List.isEmpty_iff] at h2
        rw [h2] at hmem
        simp at hmem
    unfold checkEquiv at h
    simp only [hane, hdne, Bool.false_eq_true, if_false] at h
    exact Verdict.noConfusion h

/-- Counterexample validity: REFUTED carries a world that is in the
domain, satisfies the assumptions, and genuinely distinguishes the
two expressions. -/
theorem refuted_valid (ref cand : Expr) (worlds : List World) (asm : List Expr)
    (w : World) (h : checkEquiv ref cand worlds asm = .refuted w) :
    w ∈ worlds ∧ admissible asm w = true ∧ eval ref w ≠ eval cand w := by
  unfold checkEquiv at h
  by_cases hempty : (admWorlds worlds asm).isEmpty
  · simp [hempty] at h
  · by_cases hdiff : (diffWorlds ref cand worlds asm).isEmpty
    · simp [hempty, hdiff] at h
    · simp only [hempty, hdiff, Bool.false_eq_true, if_false] at h
      have hne : diffWorlds ref cand worlds asm ≠ [] := by
        intro hnil
        rw [hnil] at hdiff
        simp at hdiff
      obtain ⟨d, ds, hds⟩ := List.exists_cons_of_ne_nil hne
      have hhead : (diffWorlds ref cand worlds asm).head! = d := by
        rw [hds]
        rfl
      have hw : w = d := by
        have : Verdict.refuted (diffWorlds ref cand worlds asm).head! =
            Verdict.refuted w := h
        injection this with hww
        rw [hhead] at hww
        exact hww.symm
      have hdmem : d ∈ diffWorlds ref cand worlds asm := by
        rw [hds]
        exact List.mem_cons_self
      obtain ⟨⟨hworld, hadm⟩, hne2⟩ := mem_diff.mp hdmem
      exact ⟨hw ▸ hworld, hw ▸ hadm, hw ▸ hne2⟩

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
    · simp only [hempty, Bool.false_eq_true, if_false] at h
      by_cases hdiff : (diffWorlds ref cand worlds asm).isEmpty
      · simp [hdiff] at h
      · simp [hdiff] at h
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
