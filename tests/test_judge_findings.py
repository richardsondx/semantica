"""Regression tests for the Gemini 4 Neon judge findings (Dec 10, 2026).

Each test names the finding it guards. See
docs/judge-report-gemini-4-neon.md.
"""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, certificate_id, verify_certificate
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.parser import parse_model_text

AGE_SOURCE = "A person must be at least 18 years old."


def check(source, model, **kw):
    interp = interpret_source(source)
    if interp.modality and not model.strip().startswith(("must(", "may(", "must_not(")):
        word = {"obligation": "must", "permission": "may",
                "prohibition": "must_not"}[interp.modality]
        model = f"{word}({model})"
    return build_certificate(source, interp, parse_model_text(model), model, **kw)


def resign(cert):
    cert["certificate_id"] = certificate_id(cert)
    return cert


# Finding 1: forged reference paired with a matching forged candidate.
def test_forged_reference_rejected():
    forged = check(AGE_SOURCE, "age > 18")
    assert forged["result"]["state"] == "REFUTED"
    # Attacker rewrites the reference to match the faulty candidate and re-signs.
    forged["reference"] = forged["candidate"]
    forged["result"] = {"state": "VERIFIED", "reasons": [], "counterexample": None,
                         "worlds_checked": 151, "admissible_worlds": 151}
    forged["certification_level"] = 4
    resign(forged)
    ok, problems = verify_certificate(forged)
    assert not ok and any("reference" in p for p in problems)


# Finding 1b: candidate_source that does not produce the candidate.
def test_forged_candidate_source_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    cert["candidate_source"] = "age > 18"
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("candidate" in p for p in problems)


# Finding 2: an AMBIGUOUS certificate must round-trip through verify.
def test_ambiguous_certificate_verifies():
    cert = check(AGE_SOURCE, "age ≥ 18",
                 extra_interpretations=[parse_model_text("age > 18")],
                 extra_interpretation_sources=["age > 18"])
    assert cert["result"]["state"] == "AMBIGUOUS"
    assert cert["result"]["counterexample"] == {"age": 18}
    ok, problems = verify_certificate(cert)
    assert ok, problems


# Finding 2b: ambiguity surfaces even when the candidate matches the
# competing interpretation instead of the reference.
def test_ambiguity_outranks_refuted():
    cert = check(AGE_SOURCE, "age > 18",
                 extra_interpretations=[parse_model_text("age > 18")],
                 extra_interpretation_sources=["age > 18"])
    assert cert["result"]["state"] == "AMBIGUOUS"
    ok, problems = verify_certificate(cert)
    assert ok, problems


# Finding 3: negated, multi-clause and exception-bearing sources are
# UNSUPPORTED, never silently misread.
@pytest.mark.parametrize("source", [
    "A person must not be at least 18 years old.",
    "A person must be at least 18 years old and at most 65 years old.",
    "A person must be at least 18 years old unless exempt.",
    "Working hours: a person must be at least 18 years old.",
    "A person must be at least 200 years old.",
    "An employee must work at least 200 hours per week.",
])
def test_g1_silent_misreadings_are_unsupported(source):
    with pytest.raises(UnsupportedSource):
        interpret_source(source)


# Finding 4a: an out-of-domain counterexample is rejected.
def test_out_of_domain_counterexample_rejected():
    cert = check(AGE_SOURCE, "age > 18")
    cert["result"]["counterexample"] = {"age": 999}
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("counterexample" in p for p in problems)


# Finding 4b: a forged certification level is rejected.
def test_forged_level_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    cert["certification_level"] = 5
    resign(cert)
    ok, problems = verify_certificate(cert)
    assert not ok and any("level" in p for p in problems)


# Finding 4c: malformed certificates return problems instead of raising.
def test_malformed_certificate_does_not_raise():
    ok, problems = verify_certificate({"version": "semantica-cert/1"})
    assert not ok and problems


# Finding 5: leading whitespace in the source keeps spans valid.
def test_leading_whitespace_source():
    source = "\n  A person must be at least 18 years old."
    interp = interpret_source(source)
    cert = build_certificate(source, interp, parse_model_text("must(age ≥ 18)"),
                             "must(age ≥ 18)")
    assert cert["result"]["state"] == "VERIFIED"
    ok, problems = verify_certificate(cert)
    assert ok, problems


# Finding 6: multi-word accompaniers keep clean variable names.
def test_g2_article_and_multiword_names():
    source = ("A person under 18 shall not enter the premises unless "
              "accompanied by a parent or a legal guardian.")
    interp = interpret_source(source)
    assert "legal_guardian" in interp.expr.variables()
    assert "a_legal_guardian" not in interp.expr.variables()
    cert = build_certificate(
        source, interp,
        parse_model_text("age ≥ 18 ∨ parent ∨ legal_guardian"),
        "age ≥ 18 ∨ parent ∨ legal_guardian")
    assert cert["result"]["state"] == "VERIFIED"
