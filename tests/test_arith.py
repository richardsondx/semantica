"""SIR arithmetic terms (Commit 4 of the deterministic climb).

Terms built from variables and exact rational constants with
+, -, * and division by a constant, plus min/max, compared
with the generalized comparison form. Verdicts stay exact:
products are rational arithmetic, never floats.
"""
from fractions import Fraction

import pytest

from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain, Expr, SIRerror, int_domain, merge_domains


def _dom(**kw):
    return Domain(variables={
        k: {"type": "int", "values": v} for k, v in kw.items()})


def test_product_parses_and_evaluates():
    e = parse_model_text("premium = insurable_earnings * premium_rate")
    assert e.kind == "compare" and e.args
    assert e.evaluate({"premium": 50, "insurable_earnings": 1000,
                       "premium_rate": Fraction(5, 100)})
    assert not e.evaluate({"premium": 51, "insurable_earnings": 1000,
                           "premium_rate": Fraction(5, 100)})


def test_fraction_constants_are_exact():
    e = parse_model_text("taxable_gain = 1/2 * gain")
    assert e.evaluate({"taxable_gain": Fraction(1, 2), "gain": 1})
    e2 = parse_model_text("rate ≥ 3/2 * base")
    assert e2.evaluate({"rate": 3, "base": 2})
    assert not e2.evaluate({"rate": 2, "base": 2})


def test_percent_inside_a_term_is_a_rational():
    e = parse_model_text("benefit = 55 percent * earnings")
    assert e.evaluate({"benefit": 55, "earnings": 100})


def test_min_max_and_caps():
    e = parse_model_text("penalty = min(1000 * days, 5000)")
    assert e.evaluate({"penalty": 5000, "days": 9})
    assert e.evaluate({"penalty": 3000, "days": 3})
    assert not e.evaluate({"penalty": 9000, "days": 9})


def test_division_by_constant_only():
    e = parse_model_text("weekly = yearly / 52")
    assert e.evaluate({"weekly": 100, "yearly": 5200})
    with pytest.raises(SIRerror):
        parse_model_text("weekly = yearly / weeks")


def test_kernel_equivalence_over_products():
    dom = _dom(x=[0, 1, 2, 7], y=[0, 1, 3, 9], z=[0, 1, 6, 14, 63])
    a = parse_model_text("z = x * y")
    b = parse_model_text("z = y * x")
    c = parse_model_text("z = x * y + 1")
    assert check_equivalence(a, b, dom, []).state == "VERIFIED"
    assert check_equivalence(a, c, dom, []).state == "REFUTED"


def test_var_versus_var_comparison():
    dom = _dom(a=[0, 5, 10], b=[0, 5, 10])
    a = parse_model_text("a ≥ b")
    b = parse_model_text("a > b")
    assert check_equivalence(a, b, dom, []).state == "REFUTED"
    assert check_equivalence(a, a, dom, []).state == "VERIFIED"


def test_json_round_trip_keeps_terms():
    e = parse_model_text(
        "contribution = rate * min(salary - exemption, cap)")
    back = Expr.from_json(e.to_json())
    assert back == e
    assert str(back) == str(e)


def test_str_round_trip_keeps_terms():
    text = "deduction = pct * (640800 - 15/100 * max(0, income - 2592100))"
    e = parse_model_text(text)
    assert parse_model_text(str(e)) == e


def test_grouped_number_commas_do_not_eat_min_args():
    e = parse_model_text("x = min(1,095, y)")
    assert e.evaluate({"x": 5, "y": 5})
