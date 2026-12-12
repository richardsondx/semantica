/-
LawLib.Agency: finite agency and causation types for job loss.

"Terminated by an employer" divided the Ontario Court of Appeal
and the Supreme Court of Canada in Rizzo & Rizzo Shoes Ltd.
(Re), [1998] 1 S.C.R. 27: the words hide who acted and what
caused the loss. These two finite types make both explicit, so
a reading of the phrase is a predicate over named causes and
agents instead of a flat boolean.

The `code` order below is the label order of
`semantica/agency.py` (`TERMINATION_CAUSES`, `DIRECT_AGENTS`):
the Python kernel enumerates the same values as bounded
integers in this order, and the `*Code` predicates are the
readings stated over those integers. The agreement theorems
prove the two statements of each reading coincide.

No imports beyond Init. No `sorry`.
-/

/-- Why a job ended. `employerVoluntary` is a direct employer
termination; `bankruptcyOrder` is a loss caused by a receiver
or court order, the Rizzo case; `employeeQuit`,
`willfulMisconduct`, and `frustration` are the causes a statute
typically carves out or leaves to its exclusion list. -/
inductive TerminationCause where
  | employerVoluntary
  | bankruptcyOrder
  | employeeQuit
  | willfulMisconduct
  | frustration
  deriving DecidableEq, Repr

/-- Who directly acted to end the job. In Rizzo the direct
agent was the trustee or court acting on the bankruptcy, not
the employer. -/
inductive DirectAgent where
  | employer
  | trusteeOrCourt
  | employee
  | operationOfLaw
  deriving DecidableEq, Repr

/-- The integer code of a cause, in the order declared in
`semantica/agency.py`. -/
def TerminationCause.code : TerminationCause → Nat
  | .employerVoluntary => 0
  | .bankruptcyOrder => 1
  | .employeeQuit => 2
  | .willfulMisconduct => 3
  | .frustration => 4

/-- The integer code of an agent, in the order declared in
`semantica/agency.py`. -/
def DirectAgent.code : DirectAgent → Nat
  | .employer => 0
  | .trusteeOrCourt => 1
  | .employee => 2
  | .operationOfLaw => 3

/-- The narrow reading (the Ontario Court of Appeal in Rizzo):
the loss counts as "terminated by an employer" only when the
direct agent is the employer. -/
abbrev DirectEmployerAct (a : DirectAgent) : Prop :=
  a = DirectAgent.employer

/-- The contextual reading (the Supreme Court of Canada in
Rizzo): the loss counts when its cause is an employer-linked
involuntary loss, a voluntary employer termination or a
bankruptcy order. Fault, quitting, and frustration are not in
this set; frustration is handled by a statute's declared
exclusion list, not by this reading. -/
abbrev EmployerLinkedInvoluntaryLoss (c : TerminationCause) :
    Prop :=
  c = TerminationCause.employerVoluntary ∨
    c = TerminationCause.bankruptcyOrder

/-- `DirectEmployerAct` stated over agent codes: code 0 is the
employer. -/
abbrev DirectEmployerActCode (a : Nat) : Prop :=
  a = 0

/-- `EmployerLinkedInvoluntaryLoss` stated over cause codes:
codes 0 and 1 are the voluntary employer termination and the
bankruptcy order. -/
abbrev EmployerLinkedInvoluntaryLossCode (c : Nat) : Prop :=
  c = 0 ∨ c = 1

/-- The code statement of the narrow reading agrees with the
inductive statement for every agent. The type is finite, so
the proof is a case split closed by `decide` on each
constructor. -/
theorem directEmployerAct_iff_code (a : DirectAgent) :
    DirectEmployerAct a ↔ DirectEmployerActCode a.code := by
  cases a <;> decide

/-- The code statement of the contextual reading agrees with
the inductive statement for every cause. -/
theorem employerLinkedInvoluntaryLoss_iff_code
    (c : TerminationCause) :
    EmployerLinkedInvoluntaryLoss c ↔
      EmployerLinkedInvoluntaryLossCode c.code := by
  cases c <;> decide

/-- The Rizzo fact under the contextual reading: a bankruptcy
order is an employer-linked involuntary loss. -/
theorem bankruptcyOrder_is_employerLinkedInvoluntaryLoss :
    EmployerLinkedInvoluntaryLoss
      TerminationCause.bankruptcyOrder :=
  Or.inr rfl

/-- The Rizzo fact under the narrow reading: a trustee or
court is not the employer acting directly, so the bankruptcy
world is exactly where the two readings part. -/
theorem trusteeOrCourt_is_not_directEmployerAct :
    ¬ DirectEmployerAct DirectAgent.trusteeOrCourt := by
  decide
