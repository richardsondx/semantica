"""Stage 1 of the A+ programme: rational constants, money units,
linear arithmetic in models, and spelled-out grounding numbers.
"""
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Expr, int_domain


def test_rational_constant_round_trip():
    e = parse_model_text("rate ≥ 1.5")
    assert e.value == Fraction(3, 2)
    back = Expr.from_json(e.to_json())
    assert back == e
    assert back.evaluate({"rate": 2}) is True
    assert back.evaluate({"rate": 1}) is False


def test_money_units_canonicalize_to_cents():
    assert parse_model_text("pay ≥ 3000 dollars") == \
        parse_model_text("pay ≥ 300000 cents")
    # The $ form carries its unit on the node; the bare form does
    # not, so the trees differ while the claims agree (Milestone 3
    # unit discipline makes the distinction visible on purpose).
    domain = int_domain("pay", 0, 1_000_000, unit="cents")
    assert check_equivalence(parse_model_text("pay ≥ $3,000"),
                             parse_model_text("pay ≥ 300000"),
                             domain, []).state == "VERIFIED"
    # The Bommarito trap, defused by units: a model that writes the
    # unit is checked in cents, so 300,000 dollars is not 300,000.
    domain = int_domain("pay", 0, 1_000_000)
    ref = parse_model_text("pay ≥ 300000 cents")
    assert check_equivalence(ref, parse_model_text("pay ≥ 3000 dollars"),
                             domain, []).state == "VERIFIED"
    assert check_equivalence(ref, parse_model_text("pay ≥ 300000 dollars"),
                             domain, []).state == "REFUTED"


def test_linear_offset_normalizes():
    assert parse_model_text("age + 1 ≥ 19") == parse_model_text("age ≥ 18")
    assert parse_model_text("age - 2 < 21") == parse_model_text("age < 23")
    assert parse_model_text("19 ≤ age + 1") == parse_model_text("age ≥ 18")


def test_spelled_out_numbers_ground():
    i = interpret_source("A person must be at least eighteen years old.")
    assert i.rules_used == ["G1-at-least"]
    assert i.expr == Expr.compare("age", ">=", 18)
    i = interpret_source(
        "An employee shall work at most forty-eight hours per week.")
    assert i.expr == Expr.compare("hours", "<=", 48)
    i = interpret_source(
        "The pension transferee has attained the age of sixty-five "
        "years before the end of the taxation year.")
    assert i.rules_used == ["G4-attained-age"]
    i = interpret_source(
        "A person who has reached sixty years of age is entitled.")
    assert i.expr == Expr.compare("age", ">=", 60)


def test_spelled_number_with_second_quantity_still_refused():
    try:
        interpret_source(
            "A person who is sixty years of age or older and has "
            "twenty years of residency is eligible.")
        assert False, "should refuse"
    except Exception as e:
        assert "spelled" in str(e) or "other" in str(e)


def test_fraction_threshold_in_kernel():
    domain = int_domain("bac", 0, 200)
    ref = parse_model_text("bac ≥ 3/2")
    assert check_equivalence(ref, parse_model_text("bac ≥ 1.5"),
                             domain, []).state == "VERIFIED"
    r = check_equivalence(ref, parse_model_text("bac ≥ 1"),
                          domain, [])
    assert r.state == "REFUTED"
    assert r.counterexample == {"bac": 1}
