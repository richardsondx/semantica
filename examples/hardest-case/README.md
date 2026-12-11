# The hardest case

Simple to state. Hard for every approach in the current debate.

## Where it comes from

Maaz (@mmaaz_98) criticized the recent wave of law formalizations:
the projects store the law as structs of strings, the proofs are
structural checks, and the reported contradictions were found by
LLMs, not by the proof checker
(x.com/mmaaz_98/status/2130481716825579639).

His sharpest example: a project reported a semantic contradiction in
a regulation with two timing conditions, one "not within 5 days" of
slaughter and one "not within 24 hours". The conditions are
{days ≥ 5, hours ≥ 24}. Both are easy to satisfy at once. There was
no contradiction in the law. There was a misreading, reported as a
finding, and no formal system anywhere in the pipeline could say so,
because the claim was never inside one.

A second example from the same debate (Ben Sovocool, via
@ClintEhrlich): a margin rule in 17 CFR 23.154 that turns on risk
factors "sufficient" to measure all material risks. Sufficiency is
where the regulation does its work, and it is deliberately open. Any
checker that assigns it a meaning by invention has stopped checking
and started legislating.

## What Semantica does with both

Run it:

```bash
python examples/hardest-case/run_hardest_case.py
```

Five checks, answers written in advance:

1. The claimed contradiction, formalized as "no case satisfies both
   conditions", is REFUTED. Witness: days 5, hours 24. Both conditions
   hold. The contradiction claim was false, and a kernel can prove it
   false, with the satisfying case printed.
2. A formalization that drops the "not" (days ≤ 5) is REFUTED, with
   the world where it parts from the declared reading.
3. A faithful formalization is VERIFIED on all 2,263 worlds in the
   declared domain.
4. A genuinely contradictory pair (days ≥ 5 with days < 5) is
   INCONSISTENT. The same kernel that cleared the false contradiction
   catches the real one. That contrast is the point: the answer is
   computed, not asserted.
5. The "sufficient" sentence is UNSUPPORTED. Semantica abstains. It
   will not invent a meaning for an open-texture term, which is the
   only honest answer a checker can give there.

## What this does and does not claim

The reference reading (days ≥ 5 and hours ≥ 24) is declared in the
script as a premise, the way every Semantica certificate declares its
grounding. The kernel does not certify that the reading is the true
legal meaning. It certifies what follows from the reading: which
claims about it are true, which are false, and where they part.

That is the layer the criticized projects are missing, and it is the
layer Semantica exists to check.
