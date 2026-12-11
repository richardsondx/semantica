"""Milestone 3: rich legal SIR. Unit discipline, calendar dates,
Hohfeldian modality, and unprioritized-conflict detection."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.kernel import check_equivalence, detect_conflicts
from semantica.parser import parse_model_text as P
from semantica.sir import Domain, Expr, date_domain, int_domain, merge_domains


def test_unit_mismatch_is_a_type_error_not_a_verdict():
    domain = int_domain("wait", 0, 200, unit="days")
    r = check_equivalence(P("wait ≥ 2 days"), P("wait ≥ 48 hours"),
                          domain, [])
    assert r.state == "UNSUPPORTED"
    assert "unit mismatch" in r.reasons[0]
    # Same unit, or no unit written: compared normally.
    r = check_equivalence(P("wait ≥ 2 days"), P("wait ≥ 2"),
                          domain, [])
    assert r.state == "VERIFIED"


def test_money_units_still_canonicalize():
    domain = int_domain("pay", 0, 1_000_000, unit="cents")
    r = check_equivalence(P("pay ≥ 300000 cents"),
                          P("pay ≥ 3000 dollars"), domain, [])
    assert r.state == "VERIFIED"
    r = check_equivalence(P("pay ≥ 300000 cents"),
                          P("pay ≥ 300000 dollars"), domain, [])
    assert r.state == "REFUTED"


def test_dates_compare_chronologically():
    domain = date_domain("deadline", "2026-01-01", "2027-12-31")
    r = check_equivalence(P("deadline ≥ 2027-01-15"),
                          P("deadline > 2027-01-14"), domain, [])
    assert r.state == "VERIFIED"
    r = check_equivalence(P("deadline ≥ 2027-01-15"),
                          P("deadline ≥ 2027-01-16"), domain, [])
    assert r.state == "REFUTED"
    assert r.counterexample == {"deadline": "2027-01-15"}


def test_hohfeldian_force_is_structural():
    domain = int_domain("age", 0, 150)
    r = check_equivalence(P("power(age ≥ 18)"), P("must(age ≥ 18)"),
                          domain, [])
    assert r.state == "REFUTED"
    r = check_equivalence(P("exemption(age ≥ 65)"),
                          P("exemption(age ≥ 65)"), domain, [])
    assert r.state == "VERIFIED"


def test_unprioritized_conflict_is_found_with_witness():
    domain = merge_domains(
        int_domain("age", 0, 150),
        Domain(variables={
            "member": {"type": "bool", "values": [False, True]}}))
    general = ("general", P("age ≥ 16"), P("age ≥ 18"))
    special = ("special", P("member"), P("age ≥ 16"))
    conflicts = detect_conflicts([general, special], domain)
    assert len(conflicts) == 1
    name_a, name_b, witness = conflicts[0]
    assert {name_a, name_b} == {"general", "special"}
    assert witness["member"] is True and witness["age"] in (16, 17)
    # With priority declared (special first), the decision list is
    # a single checkable claim, and it differs from the general
    # rule alone exactly at the conflict worlds.
    decided = Expr.decide([(P("member"), P("age ≥ 16"))], P("age ≥ 18"))
    r = check_equivalence(decided, P("age ≥ 18"), domain, [])
    assert r.state == "REFUTED"
