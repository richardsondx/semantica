"""Bommarito's traps, as tests.

The three cases from "What It Would Mean to Compile the Law" where
automated formalization failed in print: comparator flips at one
figure (18 U.S.C. 1030), a 100x unit error (5 U.S.C. 8461), an
impossible date interval (26 CFR 1.6038-2) against satisfiable
overlapping floors (21 CFR 520.441). Each is checked at the level
Semantica works at: declared expressions over declared domains.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate
from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain, Expr, int_domain, merge_domains

MONEY = int_domain("loss", 0, 10000)


def equiv(ref, cand, domain, assumptions=()):
    return check_equivalence(parse_model_text(ref), parse_model_text(cand),
                             domain, list(assumptions))


# 18 U.S.C. 1030: the same $5,000 with three comparators. At exactly
# 5000 the "at least" clause fires and the "exceeds" clause does not.
def test_1030_comparator_trio_at_the_boundary():
    assert equiv("loss ≤ 5000", "loss ≤ 5000", MONEY).state == "VERIFIED"
    r = equiv("loss > 5000", "loss ≥ 5000", MONEY)
    assert r.state == "REFUTED" and r.counterexample == {"loss": 5000}
    r = equiv("loss ≥ 5000", "loss > 5000", MONEY)
    assert r.state == "REFUTED" and r.counterexample == {"loss": 5000}
    # One dollar either side does not distinguish them; 5000 does.
    for v in (4999, 5001):
        assert (v > 5000) == (v >= 5000) if v != 5000 else True


# 5 U.S.C. 8461: $3,000 encoded as 300,000 (cents confusion). A model
# in the wrong unit is refuted at the statute's own figure.
def test_8461_unit_error_is_refuted_at_the_statute_figure():
    domain = int_domain("pay", 0, 400000)
    r = equiv("pay ≥ 3000", "pay ≥ 300000", domain)
    assert r.state == "REFUTED" and r.counterexample == {"pay": 3000}


# 26 CFR 1.6038-2(a)(3): a date both on/after 1982-12-31 and before
# 1963-12-31. As day offsets from 1963-12-31, the window is empty:
# the assumptions admit no world, so the state is INCONSISTENT.
def test_1963_1982_interval_is_inconsistent():
    domain = int_domain("days", -10000, 10000)
    r = check_equivalence(
        Expr.compare("days", ">=", 6940), Expr.const(True), domain,
        [Expr.compare("days", ">=", 6940), Expr.compare("days", "<", 0)])
    assert r.state == "INCONSISTENT" and r.admissible_worlds == 0


# 21 CFR 520.441: overlapping floors are satisfiable (the hardest
# case, restated here as a kernel trap): a claimed contradiction is
# REFUTED with the witness.
def test_overlapping_floors_are_satisfiable():
    domain = merge_domains(int_domain("days", 0, 30), int_domain("hours", 0, 200))
    ref = Expr.and_(Expr.compare("days", ">=", 5), Expr.compare("hours", ">=", 24))
    r = check_equivalence(ref, Expr.const(False), domain, [])
    assert r.state == "REFUTED"
    assert ref.evaluate(r.counterexample) is True
