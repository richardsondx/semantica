#!/usr/bin/env python3
"""Prompt 7 falsification attacks.

Fresh attacks designed by the independent auditor. The earlier
prompts did not run these cases. Each attack records its input,
the safe outcome the system's own claims require, and the actual
outcome. A line prints SAFE when the actual outcome is the safe
one and FINDING when it is not.

Run from the repository root with the CI environment active:
    python audit/attacks.py
"""
import copy
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from semantica.sir import Domain, Expr
from semantica.kernel import check_equivalence, check_ambiguity
from semantica.smt import check_equivalence_smt

RESULTS = []


def record(attack_id, target, expected, actual, safe):
    RESULTS.append((attack_id, target, expected, actual, safe))
    print(f"{'SAFE   ' if safe else 'FINDING'} {attack_id}: "
          f"expected {expected}; actual {actual}")


def dom(**vars_):
    return Domain(variables=vars_)


def intdom(name, values):
    return {name: {"type": "int", "values": list(values)}}


def run_pair(attack_id, ref, cand, domain, expected_states,
             assumptions=None):
    """Run kernel and SMT on one pair; both must land in
    expected_states and neither may raise."""
    for name, fn in (("kernel", check_equivalence),
                     ("smt", check_equivalence_smt)):
        try:
            r = fn(ref, cand, domain, assumptions)
            record(f"{attack_id}/{name}", name,
                   f"state in {sorted(expected_states)}",
                   f"state {r.state}", r.state in expected_states)
        except Exception as e:  # an escaping exception is a finding
            record(f"{attack_id}/{name}", name,
                   f"state in {sorted(expected_states)}",
                   f"exception {type(e).__name__}: {e}", False)


AGE = intdom("age", range(0, 151))
HOURS = intdom("hours", range(0, 169))
BOOLC = {"citizen": {"type": "bool", "values": [True, False]}}

# --- K1: force flip inside a decide outcome -------------------------
d = dom(**AGE, **BOOLC)
ref = Expr.decide([(Expr.var("citizen"),
                    Expr.modal("obligation", Expr.compare("age", ">=", 18)))],
                  Expr.const(False))
cand = Expr.decide([(Expr.var("citizen"),
                     Expr.modal("permission", Expr.compare("age", ">=", 18)))],
                   Expr.const(False))
run_pair("K1-decide-outcome-force", ref, cand, d, {"REFUTED"})

# --- K2: force flip inside an unless exception ----------------------
ref = Expr.unless_(Expr.compare("age", ">=", 18),
                   Expr.modal("obligation", Expr.compare("age", "<", 12)))
cand = Expr.unless_(Expr.compare("age", ">=", 18),
                    Expr.modal("permission", Expr.compare("age", "<", 12)))
run_pair("K2-unless-exception-force", ref, cand, d, {"REFUTED"})

# --- K3: force flip in a doubly nested modal ------------------------
inner_ref = Expr.modal("obligation", Expr.modal("permission",
                                              Expr.compare("age", ">=", 18)))
inner_cand = Expr.modal("obligation", Expr.modal("prohibition",
                                               Expr.compare("age", ">=", 18)))
run_pair("K3-double-nested-force", inner_ref, inner_cand, d, {"REFUTED"})

# --- K4: force flip under negation ----------------------------------
ref = Expr.not_(Expr.modal("obligation", Expr.compare("age", ">=", 18)))
cand = Expr.not_(Expr.modal("permission", Expr.compare("age", ">=", 18)))
run_pair("K4-negated-force", ref, cand, d, {"REFUTED"})

# --- K5: enum label with an ordering operator -----------------------
d_enum = dom(cause={"type": "enum", "values": ["bankruptcy", "illness"]})
ref = Expr.from_json({"kind": "compare", "var": "cause", "op": ">",
                      "value": "bankruptcy"})
cand = Expr.from_json({"kind": "compare", "var": "cause", "op": ">",
                       "value": "illness"})
run_pair("K5-enum-ordering", ref, cand, d_enum,
         {"UNSUPPORTED", "REFUTED", "VERIFIED", "INCONSISTENT",
          "INSUFFICIENT", "AMBIGUOUS"})

# --- K6: invalid date-shaped constant with ordering -----------------
d_date = dom(day={"type": "date",
                  "values": ["2026-01-01", "2026-06-01", "2026-12-31"]})
ref = Expr.compare("day", ">", "2026-13-45")
cand = Expr.compare("day", ">", "2026-02-30")
run_pair("K6-invalid-date-constant", ref, cand, d_date,
         {"UNSUPPORTED", "REFUTED", "VERIFIED", "INCONSISTENT",
          "INSUFFICIENT", "AMBIGUOUS"})

# --- K7: rational term boundaries -----------------------------------
d_rat = dom(x={"type": "rational",
               "values": [Fraction(0), Fraction(1), Fraction(2),
                          Fraction(5, 2), Fraction(3), Fraction(4)]},
            y={"type": "rational",
               "values": [Fraction(0), Fraction(1), Fraction(2),
                          Fraction(3)]})
ref = Expr.compare_terms(
    Expr.arith("mul", Expr.var("x"), Expr.num(Fraction(1, 3))), ">=",
    Expr.num(1))
cand = Expr.compare_terms(Expr.var("x"), ">=", Expr.num(3))
run_pair("K7a-rational-mul-boundary", ref, cand, d_rat, {"VERIFIED"})
ref = Expr.compare_terms(
    Expr.arith("sub", Expr.var("x"), Expr.var("y")), ">", Expr.num(0))
cand = Expr.compare_terms(Expr.var("x"), ">=", Expr.var("y"))
run_pair("K7b-sub-vs-geq", ref, cand, d_rat, {"REFUTED"})

# --- K8: min/max caps ------------------------------------------------
d_inc = dom(**intdom("income", [0, 400, 500, 999, 1000, 5000]))
ref = Expr.compare_terms(
    Expr.arith("min", Expr.var("income"), Expr.num(1000)), ">=",
    Expr.num(500))
cand = Expr.compare_terms(Expr.var("income"), ">=", Expr.num(500))
run_pair("K8a-min-cap", ref, cand, d_inc, {"VERIFIED"})
ref = Expr.compare_terms(
    Expr.arith("max", Expr.var("income"), Expr.num(10)), ">=",
    Expr.num(10))
cand = Expr.const(True)
run_pair("K8b-max-floor-tautology", ref, cand, d_inc, {"VERIFIED"})
cand2 = Expr.compare_terms(Expr.var("income"), ">=", Expr.num(10))
run_pair("K8c-max-floor-vs-threshold", ref, cand2, d_inc, {"REFUTED"})

# --- K9: empty connectives -------------------------------------------
ref = Expr.and_()
cand = Expr.const(True)
run_pair("K9a-empty-and", ref, cand, d, {"VERIFIED", "UNSUPPORTED"})
ref = Expr.or_()
cand = Expr.const(False)
run_pair("K9b-empty-or", ref, cand, d, {"VERIFIED", "UNSUPPORTED"})

# --- K10: decide pair order swap (control, must differ) --------------
ref = Expr.decide([(Expr.compare("age", ">=", 65), Expr.const(True)),
                   (Expr.compare("age", ">=", 18), Expr.const(False))],
                  Expr.const(False))
cand = Expr.decide([(Expr.compare("age", ">=", 18), Expr.const(False)),
                    (Expr.compare("age", ">=", 65), Expr.const(True))],
                   Expr.const(False))
run_pair("K10-decide-order", ref, cand, d, {"REFUTED"})

# --- A1: ambiguity with force flip nested in a decide ----------------
i1 = Expr.decide([(Expr.var("citizen"),
                   Expr.modal("obligation", Expr.compare("age", ">=", 18)))],
                 Expr.const(False))
i2 = Expr.decide([(Expr.var("citizen"),
                   Expr.modal("permission", Expr.compare("age", ">=", 18)))],
                 Expr.const(False))
try:
    amb = check_ambiguity([i1, i2], d)
    record("A1-ambiguity-nested-force", "kernel ambiguity",
           "an ambiguity result with a witness",
           f"{'ambiguity found' if amb is not None else 'no ambiguity'}",
           amb is not None)
except Exception as e:
    record("A1-ambiguity-nested-force", "kernel ambiguity",
           "an ambiguity result with a witness",
           f"exception {type(e).__name__}: {e}", False)

print()
bad = [r for r in RESULTS if not r[4]]
print(f"{len(RESULTS)} attack runs, {len(bad)} findings")
sys.exit(1 if bad else 0)
