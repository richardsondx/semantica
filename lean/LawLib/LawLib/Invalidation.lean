/-
LawLib.Invalidation: constitutional invalidation of a
provision, mirrored from `provision_status` in
`semantica/authority.py`.

A ruling carries a tier rank and the provisions it
invalidates. A provision is void at a date exactly when an
active tier 5 (constitutional) ruling invalidates it. A
lower-tier ruling with the same link voids nothing. Dates
are Nat codes in YYYYMMDD order, so comparison is
chronological. The instance below is the shape of a
provision struck down by a 2015 constitutional ruling:
in force in 2014, void in 2016, and a trial ruling with
the same link changes nothing.

No imports beyond Init. No `sorry`.
-/

namespace LawLib.Invalidation

inductive Status where
  | inForce
  | void
  deriving DecidableEq, Repr

structure Ruling where
  tier : Nat            -- 5 is the constitutional tier
  effectiveFrom : Nat   -- YYYYMMDD
  invalidates : List Nat  -- provision codes
  deriving Repr

def active (r : Ruling) (date : Nat) : Bool :=
  r.effectiveFrom ≤ date

def status (rulings : List Ruling) (provision : Nat)
    (date : Nat) : Status :=
  if rulings.any (fun r => r.tier == 5 && active r date
      && provision ∈ r.invalidates) then Status.void
  else Status.inForce

/-- A constitutional ruling effective 20150206 that
invalidates provision 7, and a trial ruling (tier 2) with
the same link effective earlier. -/
def supreme2015 : Ruling := ⟨5, 20150206, [7]⟩
def trial2010 : Ruling := ⟨2, 20100101, [7]⟩

theorem before_in_force :
    status [supreme2015, trial2010] 7 20140101
      = Status.inForce := by decide

theorem after_void :
    status [supreme2015, trial2010] 7 20160101
      = Status.void := by decide

theorem lower_tier_alone_voids_nothing :
    status [trial2010] 7 20160101 = Status.inForce := by decide

theorem other_provision_untouched :
    status [supreme2015] 8 20160101 = Status.inForce := by decide

end LawLib.Invalidation
