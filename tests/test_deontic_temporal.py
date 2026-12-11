"""Deontic modality, defeasible unless, and temporal validity.

These are the three SIR extensions from the upgrade round. Each
test states the failure it exists to prevent.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence, check_equivalence_at
from semantica.parser import parse_model_text
from semantica.sir import Expr, int_domain, merge_domains

AGE = int_domain("age", 0, 150)
SRC = "A person must be at least 18 years old."


def cert_for(model):
    interp = interpret_source(SRC)
    return build_certificate(SRC, interp, parse_model_text(model), model)


# --- Modality: may is not shall, and a bare condition is neither ----

def test_obligation_source_records_modality():
    interp = interpret_source(SRC)
    assert interp.modality == "obligation"
    cert = cert_for("must(age ≥ 18)")
    assert cert["modality"] == "obligation"
    assert cert["result"]["state"] == "VERIFIED"
    assert verify_certificate(cert) == (True, [])


def test_permission_model_of_obligation_source_is_refuted():
    cert = cert_for("may(age ≥ 18)")
    assert cert["result"]["state"] == "REFUTED"
    assert "deontic force differs" in cert["result"]["reasons"][0]
    assert verify_certificate(cert) == (True, [])


def test_bare_model_of_obligation_source_is_refuted():
    # The collapse the audit named: a bare condition silently
    # standing in for an obligation. Now it is a different claim.
    cert = cert_for("age ≥ 18")
    assert cert["result"]["state"] == "REFUTED"
    assert verify_certificate(cert) == (True, [])


def test_prohibition_model_of_obligation_source_is_refuted():
    cert = cert_for("must_not(age < 18)")
    assert cert["result"]["state"] == "REFUTED"


def test_modal_contents_still_compared():
    cert = cert_for("must(age > 18)")
    assert cert["result"]["state"] == "REFUTED"
    assert cert["result"]["counterexample"] == {"age": 18}


def test_kernel_level_modal_mismatch():
    ref = Expr.modal("obligation", Expr.compare("age", ">=", 18))
    cand = Expr.modal("permission", Expr.compare("age", ">=", 18))
    r = check_equivalence(ref, cand, AGE, [])
    assert r.state == "REFUTED"


# --- Defeasibility: unless, with priority by nesting -----------------

def test_unless_exception_suspends_the_rule():
    # Semantics, stated plainly: (R unless E) imposes R's requirement
    # only where E does not hold; where E holds it imposes nothing.
    rule = parse_model_text("(age ≥ 18) unless (parent ∨ guardian)")
    assert rule.evaluate({"age": 30, "parent": False, "guardian": False}) is True
    assert rule.evaluate({"age": 10, "parent": True, "guardian": False}) is True
    assert rule.evaluate({"age": 10, "parent": False, "guardian": False}) is False


def test_unless_priority_outer_exception_first():
    # (R unless E1) unless E2: when E2 holds, nothing is imposed,
    # even if E1 does not hold and R fails.
    expr = parse_model_text("((age ≥ 18) unless parent) unless guardian")
    assert expr.evaluate({"age": 10, "parent": False, "guardian": True}) is True
    assert expr.evaluate({"age": 10, "parent": False, "guardian": False}) is False
    assert expr.evaluate({"age": 10, "parent": True, "guardian": False}) is True


def test_lex_specialis_pattern_via_unless():
    # General rule with a specific exception: the specific provision
    # displaces the general one inside its scope. Modelled, the
    # combined rule differs from the general rule alone exactly on
    # the exception's worlds.
    domain = merge_domains(int_domain("days", 0, 30),
                           int_domain("hours", 0, 200))
    general = parse_model_text("days ≥ 5 ∧ hours ≥ 24")
    with_exception = parse_model_text("(days ≥ 5 ∧ hours ≥ 24) unless hours ≥ 120")
    r = check_equivalence(general, with_exception, domain, [])
    assert r.state == "REFUTED"
    w = r.counterexample
    assert w["hours"] >= 120 and general.evaluate(w) != with_exception.evaluate(w)


# --- Temporal validity windows ----------------------------------------

def test_equivalence_inside_and_outside_a_validity_window():
    # A threshold that changed over time: age ≥ 18 in the window
    # [0, 364], age ≥ 21 from day 365. A candidate stating the old
    # rule for all time is faithful inside the window, refuted
    # outside it.
    domain = merge_domains(int_domain("age", 0, 150), int_domain("day", 0, 730))
    old = parse_model_text("age ≥ 18")
    new = parse_model_text("age ≥ 21")
    inside = check_equivalence_at(old, old, domain, "day", 0, 364)
    assert inside.state == "VERIFIED"
    outside = check_equivalence_at(old, new, domain, "day", 365, 730)
    assert outside.state == "REFUTED"
    assert outside.counterexample["day"] >= 365
    everywhere = check_equivalence(old, new, domain, [])
    assert everywhere.state == "REFUTED"
