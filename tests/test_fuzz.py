"""Property-based fuzzing (hypothesis).

Three properties, each aimed at a failure class from the criticism
register and the external audit:

1. Kernel soundness: every REFUTED witness truly distinguishes the
   two expressions and satisfies the assumptions; VERIFIED means no
   distinguishing world exists in the declared domain.
2. Grounding safety: mutating a grounded sentence with a negation, a
   second quantity, an exception marker or a modality swap never
   produces a different grounded meaning. It grounds identically or
   refuses.
3. Certificate integrity: mutating any stated field of a certificate
   makes verify_certificate reject it.

Skipped when hypothesis is not installed, so the stdlib-only suite
still runs anywhere.
"""
import copy
import sys
from pathlib import Path

import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given, settings, strategies as st  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.certificate import build_certificate, verify_certificate  # noqa: E402
from semantica.grounding import UnsupportedSource, interpret_source  # noqa: E402
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_model_text  # noqa: E402
from semantica.sir import Expr, int_domain, merge_domains  # noqa: E402

BOOLS = ("parent", "guardian")


def expr_strategy(depth=0):
    leaves = [
        st.builds(Expr.compare, st.just("age"),
                  st.sampled_from([">=", ">", "<=", "<", "==", "!="]),
                  st.integers(0, 150)),
        st.builds(Expr.var, st.sampled_from(BOOLS)),
        st.builds(Expr.const, st.booleans()),
    ]
    if depth >= 3:
        return st.one_of(*leaves)
    inner = expr_strategy(depth + 1)
    return st.one_of(
        *leaves,
        st.builds(lambda a, b: Expr.and_(a, b), inner, inner),
        st.builds(lambda a, b: Expr.or_(a, b), inner, inner),
        st.builds(Expr.not_, inner),
    )


DOMAIN = merge_domains(
    int_domain("age", 0, 150),
    __import__("semantica.sir", fromlist=["Domain"]).Domain(variables={
        b: {"type": "bool", "values": [False, True]} for b in BOOLS}))


@given(expr_strategy(), expr_strategy())
@settings(max_examples=40, deadline=None)
def test_kernel_witnesses_are_sound(ref, cand):
    r = check_equivalence(ref, cand, DOMAIN, [])
    if r.state == "REFUTED":
        w = r.counterexample
        assert ref.evaluate(w) != cand.evaluate(w)
    elif r.state == "VERIFIED":
        for w in DOMAIN.worlds():
            assert ref.evaluate(w) == cand.evaluate(w)


MUTATIONS = [
    " Nobody may rely on this.",
    " This does not apply on Tuesdays.",
    " The fee is 500 dollars.",
    " This is subject to the regulations.",
    " A person may disregard this.",
]

BASE_SENTENCES = [
    "A person must be at least 18 years old.",
    "An employee must work at most 44 hours per week.",
    "Every person who is a Canadian citizen and who on polling day is "
    "18 years of age or older is qualified as an elector.",
]


@given(st.sampled_from(BASE_SENTENCES), st.sampled_from(MUTATIONS))
@settings(max_examples=30, deadline=None)
def test_grounding_mutations_never_change_meaning(sentence, suffix):
    before = interpret_source(sentence)
    try:
        after = interpret_source(sentence.rstrip(".") + "." + suffix)
    except UnsupportedSource:
        return  # refusal is always a safe outcome
    assert after.expr.to_json() == before.expr.to_json(), (
        "a mutation changed the grounded meaning instead of refusing")


@given(st.sampled_from([
    ("source", "text"), ("result", "state"), ("candidate_source",),
    ("scope",), ("method",), ("certification_level",),
]))
@settings(max_examples=20, deadline=None)
def test_certificate_tampering_is_rejected(path):
    interp = interpret_source("A person must be at least 18 years old.")
    cert = build_certificate("A person must be at least 18 years old.",
                             interp, parse_model_text("must(age ≥ 18)"),
                             "must(age ≥ 18)")
    assert verify_certificate(cert) == (True, [])
    bad = copy.deepcopy(cert)
    node = bad
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = "tampered"
    ok, _ = verify_certificate(bad)
    assert not ok


# --- Milestone 5 fuzz expansion: rationals, units, decide order ---

from fractions import Fraction

from semantica.kernel import detect_conflicts
from semantica.sir import date_domain


@given(st.integers(min_value=1, max_value=50),
       st.integers(min_value=1, max_value=50))
@settings(max_examples=30, deadline=None)
def test_rational_forms_agree(num, den):
    from semantica.parser import parse_model_text as P
    domain = int_domain("x", 0, 60)
    a = P(f"x ≥ {num}/{den}")
    b = P(f"x ≥ {Fraction(num, den)}") if False else \
        Expr.compare("x", ">=", Fraction(num, den))
    assert check_equivalence(a, b, domain, []).state == "VERIFIED"


@given(st.integers(min_value=0, max_value=40),
       st.integers(min_value=0, max_value=40))
@settings(max_examples=30, deadline=None)
def test_decide_order_matters_exactly_on_overlap(a, b):
    domain = int_domain("x", 0, 60)
    first = Expr.decide([(Expr.compare("x", ">=", a),
                          Expr.const(True))], Expr.const(False))
    second = Expr.decide([(Expr.compare("x", ">=", b),
                           Expr.const(True))], Expr.const(False))
    r = check_equivalence(first, second, domain, [])
    if a == b:
        assert r.state == "VERIFIED"
    else:
        assert r.state == "REFUTED"


@given(st.integers(min_value=1, max_value=28))
@settings(max_examples=15, deadline=None)
def test_date_domain_boundaries(day):
    domain = date_domain("d", "2027-01-01", "2027-01-31")
    iso = f"2027-01-{day:02d}"
    r = check_equivalence(Expr.compare("d", ">=", iso, unit="date"),
                          Expr.compare("d", ">", iso, unit="date"),
                          domain, [])
    assert r.state == "REFUTED"
    assert r.counterexample == {"d": iso}
