"""Third audit round: forge-proof Level 5 provenance, the SMT
large-domain path, certificate validity metadata, and prioritized
decision lists.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain, Expr, int_domain, merge_domains

try:
    import z3  # noqa: F401
    HAS_Z3 = True
except ImportError:
    HAS_Z3 = False
z3_required = pytest.mark.skipif(not HAS_Z3, reason="needs z3-solver")

EN = ("Every person who is a Canadian citizen and who on polling "
      "day is 18 years of age or older is qualified as an elector.")
FR = ("Tout citoyen canadien qui, le jour du scrutin, a 18 ans "
      "ou plus a qualité d'électeur.")
MODEL = "age ≥ 18 ∧ citizen ∧ on_polling_day"


def elections_cert(provenance):
    en, fr = interpret_source(EN), interpret_source(FR)
    return build_certificate(
        EN, en, parse_model_text(MODEL), MODEL,
        extra_interpretations=[fr.expr],
        extra_interpretation_sources=[MODEL],
        extra_interpretation_provenance=provenance)


# --- Level 5 provenance must ground, not merely differ -------------

def test_real_provenance_still_mints_level_5():
    cert = elections_cert([FR])
    assert cert["certification_level"] == 5
    assert verify_certificate(cert) == (True, [])


def test_dummy_provenance_mints_nothing():
    cert = elections_cert(["some arbitrary string that does not ground!"])
    assert cert["certification_level"] == 4
    assert verify_certificate(cert) == (True, [])


def test_source_with_trailing_space_mints_nothing():
    cert = elections_cert([EN + " "])
    assert cert["certification_level"] == 4
    assert verify_certificate(cert) == (True, [])


def test_forged_level_5_is_rejected_at_verify():
    cert = elections_cert(["some arbitrary string that does not ground!"])
    cert["certification_level"] = 5
    from semantica.certificate import certificate_id
    cert["certificate_id"] = certificate_id(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("certification level" in p for p in problems)


# --- Validity window and source URI are hashed, format-checked ----

def test_validity_window_and_uri_round_trip():
    interp = interpret_source(EN)
    cert = build_certificate(
        EN, interp, parse_model_text(MODEL), MODEL,
        validity_window={"effective_from": "2000-10-02",
                         "effective_until": None},
        source_uri="https://laws-lois.justice.gc.ca/eng/acts/e-2.01/")
    assert verify_certificate(cert) == (True, [])
    cert["validity_window"] = {"effective_from": "2020-01-01",
                                "effective_until": "2019-01-01"}
    from semantica.certificate import certificate_id
    cert["certificate_id"] = certificate_id(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("validity window" in p for p in problems)


# --- SMT backend above the enumeration limit -----------------------

@z3_required
def test_large_domain_smt_bypass():
    # A fine range far above the enumeration limit. The source is a
    # G3 provision; the domain is widened by hand through a kernel
    # level check using the SMT backend directly, since grounding
    # fixes its own domains.
    from semantica.smt import check_equivalence_smt
    domain = int_domain("fine", 0, 10_000_000)
    ref = parse_model_text("fine ≥ 3000")
    good = parse_model_text("fine > 2999")
    bad = parse_model_text("fine ≥ 300000")
    assert check_equivalence_smt(ref, good, domain, []).state == "VERIFIED"
    r = check_equivalence_smt(ref, bad, domain, [])
    assert r.state == "REFUTED"
    w = r.counterexample
    assert ref.evaluate(w) != bad.evaluate(w)


@z3_required
def test_large_domain_certificate_uses_smt_path():
    # Build a certificate over a hand-made interpretation whose
    # domain exceeds the enumeration limit: issuance must take the
    # SMT path (world counts 0, reason names the bypass), and
    # re-running the decision procedure reproduces the verdict.
    # (verify_certificate itself re-grounds the source, so a
    # hand-made interpretation is exercised here at the decide
    # layer, which is the layer the bypass changes.)
    from semantica.certificate import _decide
    from semantica.grounding import Interpretation
    interp = Interpretation(
        expr=parse_model_text("fine ≥ 3000"),
        domain=Domain(variables={
            "fine": {"type": "int", "values": list(range(0, 200_000))}}),
        rules_used=[], spans=[{"start": 0, "end": 4, "text": "fine",
                               "rule": "manual"}],
        quantity="fine")
    src = "fine print"
    cert = build_certificate(src, interp, parse_model_text("fine > 2999"),
                             "fine > 2999", backend="smt")
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["result"]["worlds_checked"] == 0
    assert any("enumeration" in r for r in cert["result"]["reasons"])
    again = _decide(src, interp.expr, parse_model_text("fine > 2999"),
                    interp.domain, [], interp.spans, [], backend="smt")
    assert again.state == "VERIFIED"


# --- Prioritized decision lists ------------------------------------

def test_decide_exception_inverts_the_default():
    # General rule: minors are not admitted. Priority exception:
    # accompanied minors are admitted. The exception inverts the
    # outcome, which unless (a suspension to True of one fixed
    # reading) cannot express against a prohibition default.
    domain = merge_domains(int_domain("age", 0, 30),
                           Domain(variables={
                               "parent": {"type": "bool",
                                          "values": [False, True]}}))
    rules = Expr.decide(
        [(Expr.var("parent"), Expr.const(True))],
        Expr.compare("age", ">=", 18))
    # Accompanied minor: admitted by the priority rule.
    assert rules.evaluate({"age": 10, "parent": True}) is True
    # Unaccompanied minor: default applies, not admitted.
    assert rules.evaluate({"age": 10, "parent": False}) is False
    assert rules.evaluate({"age": 20, "parent": False}) is True
    # The plain entry-rule disjunction agrees here...
    plain = parse_model_text("age ≥ 18 ∨ parent")
    assert check_equivalence(rules, plain, domain, []).state == "VERIFIED"
    # ...but priority order is not decoration: putting the age rule
    # first with the exception as default changes who is admitted,
    # and the kernel catches it.
    swapped = Expr.decide(
        [(Expr.compare("age", ">=", 18), Expr.const(True)),
         (Expr.compare("age", "<", 18), Expr.const(False))],
        Expr.var("parent"))
    assert check_equivalence(rules, swapped, domain, []).state == "REFUTED"


def test_decide_json_round_trip():
    rules = Expr.decide([(Expr.var("parent"), Expr.const(True))],
                        Expr.compare("age", ">=", 18))
    back = Expr.from_json(rules.to_json())
    assert back.to_json() == rules.to_json()
    assert back.evaluate({"age": 10, "parent": True}) is True


# --- Proof-carrying UNSAT for large-domain VERIFIED ----------------

cvc5_required = pytest.mark.skipif(
    __import__("importlib").util.find_spec("cvc5") is None,
    reason="needs cvc5")


@cvc5_required
@z3_required
def test_large_domain_verified_carries_unsat_proof_pin():
    from semantica.certificate import _decide
    from semantica.grounding import Interpretation
    interp = Interpretation(
        expr=parse_model_text("fine ≥ 3000"),
        domain=Domain(variables={
            "fine": {"type": "int", "values": list(range(0, 200_000))}}),
        rules_used=[], spans=[{"start": 0, "end": 4, "text": "fine",
                               "rule": "manual"}],
        quantity="fine")
    cert = build_certificate("fine print", interp,
                             parse_model_text("fine > 2999"),
                             "fine > 2999", backend="smt")
    pin = cert["result"]["unsat_proof"]
    assert pin is not None and pin["solver"] == "cvc5"
    assert len(pin["sha256"]) == 64
    assert any("cvc5 independently proved" in r
               for r in cert["result"]["reasons"])
