/-
Semantica.lean — root module of the Semantica Lake package (skeleton).

Phase 2 scope, stated plainly: this module is the importable entry
point (`import Semantica`) for the native Lean package. It carries
only what builds standalone today: the package version and the
verdict vocabulary shared with the Python kernel
(`semantica/kernel.py` STATES).

It does NOT yet re-export `lean/SemanticaKernel.lean` or
`lean/LawLib/`: neither is a Lake library in this repository today
(see BUILD_NOTES.md). Restructuring them is a later phase.
-/

namespace Semantica

/-- Package version, kept in step with the Python package. -/
def version : String := "0.2.0"

/-- The six kernel states, mirroring `STATES` in
`semantica/kernel.py`. A state is a formal-correspondence result
only; the 13 verification dimensions are reported separately by
the Python SDK and are never collapsed into this type. -/
inductive Verdict where
  | verified
  | refuted
  | ambiguous
  | inconsistent
  | insufficient
  | unsupported
deriving DecidableEq, Repr

/-- The name the Python kernel uses for each state. -/
def Verdict.name : Verdict → String
  | .verified => "VERIFIED"
  | .refuted => "REFUTED"
  | .ambiguous => "AMBIGUOUS"
  | .inconsistent => "INCONSISTENT"
  | .insufficient => "INSUFFICIENT"
  | .unsupported => "UNSUPPORTED"

end Semantica
