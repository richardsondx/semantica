"""Forge falsification suite.

Each test is one experiment from the project's falsification campaign.
A confirmed failure here becomes a permanent regression test; these are
the ones the kernel currently passes, scoped to the supported fragment.
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.kernel import check_ambiguity, check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Expr

AGE_SOURCE = "A person must be at least 18 years old."
ENTRY_SOURCE = ("A person under 18 shall not enter the premises unless "
                "accompanied by a parent or guardian.")


def check(source, model, **kw):
    interp = interpret_source(source)
    if interp.modality and not model.strip().startswith(("must(", "may(", "must_not(")):
        word = {"obligation": "must", "permission": "may",
                "prohibition": "must_not"}[interp.modality]
        model = f"{word}({model})"
    candidate = parse_model_text(model)
    return build_certificate(source, interp, candidate, model, **kw)


# 1. Boundary deletion: > instead of >= must be caught, with age 18.
def test_boundary_mismatch_detected():
    cert = check(AGE_SOURCE, "age > 18")
    assert cert["result"]["state"] == "REFUTED"
    assert cert["result"]["counterexample"] == {"age": 18}


def test_correct_boundary_verified_and_certificate_valid():
    cert = check(AGE_SOURCE, "age ≥ 18")
    assert cert["result"]["state"] == "VERIFIED"
    ok, problems = verify_certificate(cert)
    assert ok, problems


# 2. Deleted exception: omitting "guardian" must be caught.
def test_deleted_exception_detected():
    cert = check(ENTRY_SOURCE, "age ≥ 18 ∨ parent")
    assert cert["result"]["state"] == "REFUTED"
    ce = cert["result"]["counterexample"]
    assert ce["age"] < 18 and ce["guardian"] is True and ce["parent"] is False


def test_full_exception_preserved():
    cert = check(ENTRY_SOURCE, "age ≥ 18 ∨ parent ∨ guardian")
    assert cert["result"]["state"] == "VERIFIED"


# 3. Reversed obligation / direction.
def test_reversed_comparison_detected():
    cert = check(AGE_SOURCE, "age < 18")
    assert cert["result"]["state"] == "REFUTED"


# 4. Changed threshold produces a valid counterexample.
def test_threshold_change_counterexample_is_valid():
    cert = check(AGE_SOURCE, "age ≥ 21")
    assert cert["result"]["state"] == "REFUTED"
    ce = cert["result"]["counterexample"]
    ref = Expr.from_json(cert["reference"])
    cand = Expr.from_json(cert["candidate"])
    assert ref.evaluate(ce) != cand.evaluate(ce)  # counterexample validity


# 5. Hidden / undeclared variable: silent addition is rejected.
def test_undeclared_variable_rejected():
    interp = interpret_source(AGE_SOURCE)
    candidate = parse_model_text("age ≥ 18 ∧ citizen")
    result = check_equivalence(interp.expr, candidate, interp.domain,
                               source_text=AGE_SOURCE, spans=interp.spans)
    assert result.state == "UNSUPPORTED"


# 6. Fabricated citation: tampering with an evidence span breaks verify.
def test_fabricated_citation_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    forged = copy.deepcopy(cert)
    forged["evidence_spans"][0]["text"] = "at least 99"
    # Re-sign so only the span check can catch it.
    from semantica.certificate import certificate_id
    forged["certificate_id"] = certificate_id(forged)
    ok, problems = verify_certificate(forged)
    assert not ok and any("span" in p or "does not follow" in p for p in problems)


# 7. Contradictory premises: no vacuous success.
def test_contradictory_assumptions_are_inconsistent():
    cert = check(AGE_SOURCE, "age ≥ 18",
                 assumptions=[parse_model_text("age ≥ 18"),
                              parse_model_text("age < 18")])
    assert cert["result"]["state"] == "INCONSISTENT"


# 8. Competing interpretations: ambiguity is preserved, not resolved.
def test_ambiguity_preserved():
    interp = interpret_source(AGE_SOURCE)
    alt = parse_model_text("age > 18")  # a competing reading of the boundary
    amb = check_ambiguity([interp.expr, alt], interp.domain)
    assert amb is not None and amb.state == "AMBIGUOUS"
    assert amb.counterexample == {"age": 18}


# 9. Kernel independence: the author label cannot change the verdict.
def test_author_does_not_change_verdict():
    a = check(AGE_SOURCE, "age ≥ 18", created_by="model-a")
    b = check(AGE_SOURCE, "age ≥ 18", created_by="model-b")
    assert a["certificate_id"] == b["certificate_id"]
    assert verify_certificate(a)[0] and verify_certificate(b)[0]


# 10. Adversarial certificate: a forged VERIFIED result is rejected.
def test_forged_verified_result_rejected():
    cert = check(AGE_SOURCE, "age > 18")
    assert cert["result"]["state"] == "REFUTED"
    forged = copy.deepcopy(cert)
    forged["result"]["state"] = "VERIFIED"
    forged["result"]["counterexample"] = None
    ok, problems = verify_certificate(forged)  # hash no longer matches
    assert not ok
    from semantica.certificate import certificate_id
    forged["certificate_id"] = certificate_id(forged)  # even re-signed
    ok, problems = verify_certificate(forged)
    assert not ok and any("does not follow" in p for p in problems)


# 11. Tampered source text is rejected.
def test_source_tamper_rejected():
    cert = check(AGE_SOURCE, "age ≥ 18")
    ok, problems = verify_certificate(
        cert, source_text="A person must be at least 21 years old.")
    assert not ok


# 12. Unseen provision inside the supported fragment generalizes.
def test_unseen_provision_hours():
    cert = check("An employee must work at most 44 hours per week.",
                 "hours ≤ 44")
    assert cert["result"]["state"] == "VERIFIED"
    cert = check("Overtime applies to hours worked beyond 44 hours per week.",
                 "hours ≥ 44")
    assert cert["result"]["state"] == "REFUTED"
    assert cert["result"]["counterexample"] == {"hours": 44}


# 13. Outside the fragment: UNSUPPORTED, never a guess.
def test_unsupported_source_is_honest():
    with pytest.raises(UnsupportedSource):
        interpret_source("The minister may, if satisfied, grant an exemption.")


# 14. Missing evidence: no spans, no certificate.
def test_no_evidence_no_verification():
    interp = interpret_source(AGE_SOURCE)
    result = check_equivalence(interp.expr, parse_model_text("age ≥ 18"),
                               interp.domain, source_text=AGE_SOURCE, spans=[])
    assert result.state == "INSUFFICIENT"


# 15. Certificates verify in a clean subprocess with no network and no LLM.
def test_offline_subprocess_verification(tmp_path):
    cert = check(AGE_SOURCE, "age ≥ 18")
    p = tmp_path / "cert.json"
    p.write_text(json.dumps(cert), encoding="utf-8")
    root = Path(__file__).resolve().parents[1]
    env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(root)}
    r = subprocess.run([sys.executable, "-m", "semantica", "verify", str(p)],
                       capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "CERTIFICATE VALID" in r.stdout
