#!/usr/bin/env python3
"""The hardest case: a contradiction that is not one, and a word no
checker may invent a meaning for.

Source of the pattern: Maaz (@mmaaz_98)'s critique of the recent wave
of law formalizations (x.com/mmaaz_98/status/2130481716825579639). A
project reported a semantic contradiction in a regulation about animal
treatment timing: one condition said not within 5 days of slaughter,
another said not within 24 hours. The set {days >= 5, hours >= 24} is
easy to satisfy. The contradiction existed only in a reader's parse.
Lean never found it, and Lean could never have cleared it either,
because the claim lived outside the formal system.

This script puts that claim inside a formal system, Semantica's
kernel, and lets the kernel answer it. It also runs the second case
from the same debate: an open-texture word ("sufficient", from
17 CFR 23.154(b), raised in the replies) that no honest checker may
formalize by invention.

Five checks, each with its expected answer written here in advance:

1. The claimed contradiction is REFUTED, with a witness world.
2. A formalization that drops the "not" is REFUTED, at the boundary.
3. A faithful formalization is VERIFIED on every world in the domain.
4. A genuinely contradictory pair of conditions is INCONSISTENT.
   The kernel can tell a real contradiction from a claimed one.
5. The "sufficient" sentence is UNSUPPORTED. The system abstains.

One honesty note, stated in the open (an external audit raised
it, and Milestone 4 closed it): the reference below began as a
declared premise, because the strict pipeline does not ground
the regulation's English text for this shape, and check 0 still
proves that: the paraphrase returns UNSUPPORTED from
interpret_source. The compositional pipeline (C1) now grounds the
paraphrase directly, clause by clause with spans, and check 0
verifies that its reference is exactly the declared premise, with
prohibition force read from the text. The declared premise stays
in the script as the independent expectation the grounded
reference is checked against.

    python examples/hardest-case/run_hardest_case.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from semantica.grounding import UnsupportedSource, interpret_source
from semantica.kernel import check_equivalence
from semantica.sir import Domain, Expr, merge_domains, int_domain

DOMAIN = merge_domains(int_domain("days", 0, 30), int_domain("hours", 0, 72))
REFERENCE = Expr.and_(Expr.compare("days", ">=", 5),
                      Expr.compare("hours", ">=", 24))

SUFFICIENT = ("The initial margin model shall use risk factors sufficient "
              "to measure all material price risks inherent in the "
              "transactions.")


PARAPHRASE = ("The treatment shall not be administered within 5 days of "
              "slaughter and shall not be administered within 24 hours "
              "of slaughter.")


def run() -> list:
    out = []

    try:
        interpret_source(PARAPHRASE)
        strict_refuses = False
    except UnsupportedSource:
        strict_refuses = True
    from semantica.compositional import interpret_source_compositional
    comp = interpret_source_compositional(PARAPHRASE)
    grounded_ok = check_equivalence(
        REFERENCE, comp.expr, DOMAIN).state == "VERIFIED" \
        and comp.modality == "prohibition" and strict_refuses
    out.append(("0. The regulation's own text grounds compositionally "
                "to exactly the declared premise (the strict pipeline "
                "still refuses it, as documented)",
                type("R", (), {"state": "VERIFIED" if grounded_ok
                               else "REFUTED",
                               "counterexample": None})(),
                "VERIFIED", grounded_ok))

    claimed_contradiction = check_equivalence(REFERENCE, Expr.const(False), DOMAIN)
    out.append(("1. Claimed contradiction: 'no case can satisfy both conditions'",
                claimed_contradiction, "REFUTED",
                claimed_contradiction.counterexample == {"days": 5, "hours": 24}))

    dropped_negation = Expr.and_(Expr.compare("days", "<=", 5),
                                 Expr.compare("hours", ">=", 24))
    r2 = check_equivalence(REFERENCE, dropped_negation, DOMAIN)
    ce2 = r2.counterexample or {}
    out.append(("2. Dropped negation: 'within 5 days' read without the 'not'",
                r2, "REFUTED",
                bool(ce2) and REFERENCE.evaluate(ce2) != dropped_negation.evaluate(ce2)))

    r3 = check_equivalence(REFERENCE, REFERENCE, DOMAIN)
    out.append(("3. Faithful formalization of both conditions",
                r3, "VERIFIED", r3.admissible_worlds == DOMAIN.size()))

    r4 = check_equivalence(Expr.compare("hours", ">=", 24),
                           Expr.compare("hours", ">=", 24), DOMAIN,
                           assumptions=[Expr.compare("days", ">=", 5),
                                        Expr.compare("days", "<", 5)])
    out.append(("4. A real contradiction: 'days >= 5' together with 'days < 5'",
                r4, "INCONSISTENT", r4.admissible_worlds == 0))

    try:
        interpret_source(SUFFICIENT)
        state5, ok5 = "GROUNDED (unexpected)", False
    except UnsupportedSource:
        state5, ok5 = "UNSUPPORTED", True
    out.append(("5. Open texture: 'risk factors sufficient to measure all "
                "material price risks'", state5, "UNSUPPORTED", ok5))
    return out


def main() -> int:
    print("Reference reading, declared as a premise: a treatment is allowed "
          "only when days >= 5 AND hours >= 24.")
    print(f"Domain: days 0..30, hours 0..72 ({DOMAIN.size()} worlds).\n")
    all_ok = True
    for title, result, expected, ok in run():
        state = result.state if hasattr(result, "state") else result
        ce = getattr(result, "counterexample", None)
        print(title)
        print(f"  Semantica: {state} (expected {expected})"
              + (f"  counterexample/witness: {ce}" if ce else ""))
        print(f"  {'PASS' if ok and state == expected else 'FAIL'}")
        all_ok = all_ok and ok and state == expected
    print("\nHARD CASE:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
