"""Adversarial corpus: verification scope.

A VERIFIED verdict is a claim about a declared domain under
declared assumptions, and nothing else. These cases pin the
boundary: agreement inside a finite domain, disagreement one
step outside it, assumptions that exclude the counterexample,
and inputs the system must refuse rather than decide.
"""
import pytest

from semantica.certificate import _decide
from semantica.grounding import interpret_source
from semantica.kernel import check_equivalence, check_equivalence_at
from semantica.parser import parse_expression as P
from semantica.sir import int_domain


def test_agreement_inside_finite_domain_only():
    # Oracle: age >= 18 and age >= 18 and age <= 150 agree on
    # every age in 0..150 and differ at 151. Both halves are
    # the claim; the first is not evidence for the second.
    ref, cand = P("age >= 18"), P("age >= 18 and age <= 150")
    assert check_equivalence(ref, cand, int_domain("age", 0, 150)).state \
        == "VERIFIED"
    r = check_equivalence(ref, cand, int_domain("age", 0, 200))
    assert r.state == "REFUTED"
    assert r.counterexample["age"] == 151


def test_assumption_can_exclude_the_counterexample():
    # Oracle: under the declared assumption age >= 21, the two
    # claims agree on every admissible world. The verdict is
    # scoped to that assumption and says so in its counts.
    r = check_equivalence(P("age >= 18"), P("age >= 21"),
                          int_domain("age", 0, 150),
                          assumptions=[P("age >= 21")])
    assert r.state == "VERIFIED"
    assert r.admissible_worlds == 130


def test_hidden_assumption_variable_refused():
    # An assumption over an undeclared variable is a hidden
    # premise. The kernel refuses it as UNSUPPORTED.
    r = check_equivalence(P("age >= 18"), P("age >= 18"),
                          int_domain("age", 0, 150),
                          assumptions=[P("income >= 1")])
    assert r.state == "UNSUPPORTED"


def test_undeclared_candidate_variable_refused():
    r = check_equivalence(P("age >= 18"), P("age >= 18 and income >= 1"),
                          int_domain("age", 0, 150))
    assert r.state == "UNSUPPORTED"


def test_temporal_window_scopes_the_claim():
    # Oracle: within days 0..100 the added bound day <= 100 is
    # always true, so the claims agree in the window. The same
    # pair checked without the window differs at day 101.
    from semantica.sir import merge_domains
    domain = merge_domains(int_domain("age", 0, 150),
                           int_domain("day", 0, 200))
    ref = P("age >= 18")
    cand = P("age >= 18 and day <= 100")
    r = check_equivalence_at(ref, cand, domain, "day", 0, 100)
    assert r.state == "VERIFIED"
    assert check_equivalence(ref, cand, domain).state == "REFUTED"


def test_unresolved_external_scope_blocks_certification():
    # A source carrying an unresolved statutory exception
    # marker must not certify even a locally correct condition:
    # the decision procedure returns INSUFFICIENT before any
    # equivalence is decided.
    src = ("A person must be at least 18 years old, subject to "
           "the exceptions set out in section 9.")
    interp = interpret_source(
        "A person must be at least 18 years old.")
    r = _decide(src, interp.expr, interp.expr, interp.domain, [],
                interp.spans, [], modality=None, backend="exhaustive")
    assert r.state == "INSUFFICIENT"


def test_opaque_fallback_blocks_certification():
    # Spans that are all opaque fallbacks carry no independent
    # condition to check: INSUFFICIENT, never VERIFIED.
    src = "A person must be at least 18 years old."
    interp = interpret_source(src)
    spans = [dict(s, opaque_fallback=True) for s in interp.spans]
    r = _decide(src, interp.expr, interp.expr, interp.domain, [],
                spans, [], modality=None, backend="exhaustive")
    assert r.state == "INSUFFICIENT"
