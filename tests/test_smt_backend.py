"""The integrated SMT backend (skipped when z3-solver is absent).

The backend must agree with the exhaustive kernel, its witnesses
must replay, and a certificate issued through it must verify, with
verification re-running the exhaustive kernel as the cross-check.
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("z3")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate  # noqa: E402
from semantica.grounding import interpret_source  # noqa: E402
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_model_text  # noqa: E402
from semantica.sir import int_domain  # noqa: E402
from semantica.smt import check_equivalence_smt  # noqa: E402

AGE = int_domain("age", 0, 150)
SRC = "A person must be at least 18 years old."


@pytest.mark.parametrize("ref,cand", [
    ("age ≥ 18", "age ≥ 18"), ("age ≥ 18", "age > 18"),
    ("age ≥ 18", "age > 17"), ("age < 65", "age ≤ 64"),
    ("age ≥ 18 ∧ age ≤ 65", "age > 17 ∧ age < 66"),
])
def test_smt_agrees_with_kernel(ref, cand):
    a = check_equivalence(parse_model_text(ref), parse_model_text(cand), AGE, [])
    b = check_equivalence_smt(parse_model_text(ref), parse_model_text(cand), AGE, [])
    assert a.state == b.state
    if b.state == "REFUTED":
        w = b.counterexample
        assert parse_model_text(ref).evaluate(w) != parse_model_text(cand).evaluate(w)


def test_smt_certificate_verifies_with_method_recorded():
    interp = interpret_source(SRC)
    cert = build_certificate(SRC, interp, parse_model_text("must(age ≥ 18)"),
                             "must(age ≥ 18)", backend="smt")
    assert cert["result"]["state"] == "VERIFIED"
    assert cert["method"].startswith("SMT (z3)")
    assert verify_certificate(cert) == (True, [])
