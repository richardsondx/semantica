import CaLaw.Semantics.Tax
import LawLib.Deontic.KD

namespace Pilot
open CaLaw.Rules CaLaw.Semantics LawLib.Deontic

-- Hypothetical reporting policy, independent of the meaning of the statute.
-- The amount calculation is the only consumer fact used by the policy.
def positive (wi : Nat) :=
  !amountLe (benefit2Single ⟨wi,1⟩ ⟨0,1⟩) ⟨0,1⟩
def reference (wi : Nat) :=
  !amountLe (cwbSingleReference ⟨wi,1⟩ ⟨0,1⟩) ⟨0,1⟩
def policy (wi : Nat) := KD.check ⟨⟨[0,1],fun _ v => v == 1⟩,0,
  fun v => v == 1 && positive wi⟩

theorem correspondence (wi : Nat) : reference wi = true ↔ policy wi = true := by
  have eq : positive wi = reference wi := by
    unfold positive reference
    rw [benefit2Single_eq_reference]
  unfold policy
  rw [eq]
  cases reference wi <;> decide

example : positive 2999 = false := by decide +kernel
example : positive 3000 = false := by decide +kernel
example : positive 3001 = true := by decide +kernel
example : amountEq (benefit2Single ⟨3001,1⟩ ⟨0,1⟩) ⟨27,100⟩ := by decide +kernel
example : amountEq (benefit2Single ⟨9000,1⟩ ⟨0,1⟩) ⟨1395,1⟩ := by decide +kernel
end Pilot

namespace Pilot
-- Synthetic paired readings, not statutory quotations.
-- EN: Report the positive amount by the end of day 30.
-- FR: Déclarer le montant positif au plus tard le trentième jour.
def english (income day : Nat) := positive income && decide (day ≤ 30)
def french (income day : Nat) := reference income && decide (day < 31)
def alteredFrench (income day : Nat) := reference income && decide (day < 30)

theorem paired (income day : Nat) : english income day = french income day := by
  unfold english french positive reference
  rw [CaLaw.Semantics.benefit2Single_eq_reference]
  have h : day ≤ 30 ↔ day < 31 := by omega
  simp only [h]

example : english 3001 30 ≠ alteredFrench 3001 30 := by decide +kernel
end Pilot
