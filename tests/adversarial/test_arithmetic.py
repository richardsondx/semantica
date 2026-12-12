"""Adversarial corpus: arithmetic semantics.

Expected outcomes are established by integer and rational
arithmetic done by hand, or by the fractions module acting as an
independent oracle. SIR arithmetic is exact rational arithmetic
over signed integers: it has no Nat type, no division operator,
and no modulo operator. Inputs that need those semantics must
be refused, never silently reinterpreted. The Lean bridge owns
typed arithmetic; the textual path into SIR refuses it, and the
parser cases here pin that refusal.
"""
from fractions import Fraction

import pytest

from semantica.kernel import check_equivalence
from semantica.parser import parse_expression, parse_model_text
from semantica.sir import Domain, Expr, SIRerror, int_domain

AGE = int_domain("age", 0, 200)


def verdict(ref_text, cand_text, domain=AGE):
    return check_equivalence(parse_expression(ref_text),
                             parse_expression(cand_text), domain).state


# Signed subtraction in SIR is ordinary integer subtraction.
# Oracle: age - 18 >= 0 holds exactly when age >= 18.
@pytest.mark.parametrize("cand", [
    "age - 18 >= 0", "age + 18 >= 36", "age - 18 > 0 or age == 18",
    "0 <= age - 18", "age - 18 >= 1 or age == 18",
])
def test_signed_subtraction_equivalences(cand):
    assert verdict("age >= 18", cand) == "VERIFIED"


def test_signed_subtraction_distinguishes_below_zero():
    # Oracle: at age 0, age - 18 = -18 < 0 in signed arithmetic,
    # so age - 18 >= -20 is true where age >= 18 is false.
    assert verdict("age >= 18", "age - 18 >= -20") == "REFUTED"


def test_nat_subtraction_shape_is_not_sir_semantics():
    # The historical false verification read Nat subtraction as
    # signed subtraction. On the textual path a Lean definition
    # carrying arithmetic is refused outright, so the shape can
    # never reach the kernel as a Lean claim.
    with pytest.raises(SIRerror):
        parse_model_text("def elector (age : Nat) : Prop := age - 18 >= 0")


def test_nested_arithmetic():
    # Oracle: (age - 18) - 2 >= 0 exactly when age >= 20.
    assert verdict("age >= 20", "(age - 18) - 2 >= 0") == "VERIFIED"
    # Oracle: age - (18 - 2) = age - 16, true at 17, so the pair
    # differs from age >= 20 at age 17, 18 and 19.
    assert verdict("age >= 20", "age - (18 - 2) >= 0") == "REFUTED"


def test_division_by_constant_is_exact_rational():
    # Oracle: age / 2 >= 9 exactly when age >= 18, with exact
    # rational division (age 17 gives 17/2 < 9).
    assert verdict("age >= 18", "age / 2 >= 9") == "VERIFIED"
    # Oracle: age / 3 >= 6 exactly when age >= 18.
    assert verdict("age >= 18", "age / 3 >= 6") == "VERIFIED"


def test_division_by_zero_refused():
    with pytest.raises(SIRerror):
        parse_expression("age / 0 >= 1")


def test_division_by_variable_refused():
    # Division is by a nonzero constant only in this fragment.
    with pytest.raises(SIRerror):
        parse_expression("age / age >= 1")


def test_modulo_refused():
    # There is no modulo token in the fragment. A modulo claim
    # must fail to parse, never be read as something else.
    with pytest.raises(SIRerror):
        parse_expression("age % 2 == 0")


def test_negative_operands():
    # Oracle: -age <= -18 exactly when age >= 18.
    assert verdict("age >= 18", "-age <= -18") == "VERIFIED"
    # Oracle: 18 - age <= 0 exactly when age >= 18.
    assert verdict("age >= 18", "18 - age <= 0") == "VERIFIED"


def test_min_max():
    # Oracle: min(age, 65) >= 18 exactly when age >= 18.
    assert verdict("age >= 18", "min(age, 65) >= 18") == "VERIFIED"
    # Oracle: max(age, 18) >= 19 exactly when age >= 19.
    assert verdict("age >= 19", "max(age, 18) >= 19") == "VERIFIED"
    # Oracle: min(age, 65) <= 65 is true at every age.
    assert verdict("true", "min(age, 65) <= 65") == "VERIFIED"


def test_nonlinear_terms():
    # Oracle: age * age >= 324 exactly when age >= 18 on
    # age in 0..200 (squares are monotone on non-negative ages).
    assert verdict("age >= 18", "age * age >= 324") == "VERIFIED"
    # Oracle: age * 2 >= 36 exactly when age >= 18.
    assert verdict("age >= 18", "age * 2 >= 36") == "VERIFIED"


def test_decimal_constants_are_exact():
    # Oracle: 0.1 is the exact rational 1/10 in this system, so
    # on a grid of twentieths, x >= 0.1 and x >= 1/10 coincide,
    # and x >= 0.1 differs from x >= 0.05 at x = 1/20.
    grid = Domain(variables={"x": {
        "type": "rational",
        "values": [Fraction(i, 20) for i in range(0, 21)]}})
    ref = Expr.compare("x", ">=", Fraction(1, 10))
    cand = parse_expression("x >= 0.1")
    assert check_equivalence(ref, cand, grid).state == "VERIFIED"
    cand2 = parse_expression("x >= 0.05")
    r = check_equivalence(ref, cand2, grid)
    assert r.state == "REFUTED"
    assert r.counterexample["x"] == Fraction(1, 20)


def test_fraction_constants():
    # Oracle: 3/2 is exact; age >= 3/2 on integer ages is
    # age >= 2.
    assert verdict("age >= 2", "age >= 3/2") == "VERIFIED"


def test_thousands_separator():
    income = int_domain("income", 0, 10000)
    assert verdict("income >= 1000", "income >= 1,000", income) \
        == "VERIFIED"
