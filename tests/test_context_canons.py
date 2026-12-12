"""Statutory context bundles and the Rizzo canons, over the
generalized canon machinery: scopes are declared Expr
predicates on the context, and the canons evaluate readings
over the worlds of the case domain.
"""
from semantica.agency import agency_domain
from semantica.canons import apply_canons
from semantica.context import StatutoryContext
from semantica.rizzo import READINGS, rizzo_context

DOM = agency_domain()


def test_context_hashes_are_stable_and_checkable():
    ctx = rizzo_context()
    assert ctx.validation_problems() == [] or ctx.pinned_hashes
    again = StatutoryContext.from_json(ctx.to_json())
    assert again.validation_problems() == []
    assert again.hashes() == ctx.hashes()
    assert again.protected_scope == ctx.protected_scope
    assert again.excluded_scope == ctx.excluded_scope


def test_tampered_sibling_fails_validation():
    ctx = rizzo_context()
    data = ctx.to_json()
    data["siblings"][0]["text"] = data["siblings"][0]["text"] \
        .replace("quits", "is dismissed")
    bad = StatutoryContext.from_json(data)
    assert bad.validation_problems() != []


def test_tampered_scope_fails_validation():
    ctx = rizzo_context()
    data = ctx.to_json()
    data["scopes"]["protected"] = None
    bad = StatutoryContext.from_json(data)
    assert bad.validation_problems() != []


def test_canons_off_selects_nothing():
    out = apply_canons(rizzo_context(), READINGS, [], DOM)
    assert out["selected"] is None
    assert out["applied"] == []


def test_expressio_unius_rejects_the_narrow_reading():
    out = apply_canons(rizzo_context(), READINGS,
                       ["Canon-Expressio-Unius"], DOM)
    assert "ONCA-narrow" in out["rejected"]
    reason = out["rejected"]["ONCA-narrow"]
    assert "bankruptcy_order" in reason or \
        "employer_voluntary" in reason
    assert "SCC-contextual" in out["survivors"]


def test_both_canons_select_the_contextual_reading():
    out = apply_canons(rizzo_context(), READINGS,
                       ["Canon-Expressio-Unius",
                        "Canon-Remedial-Liberal"], DOM)
    assert out["selected"] == "SCC-contextual"
    assert out["applied"] == ["Canon-Expressio-Unius",
                              "Canon-Remedial-Liberal"]


def test_remedial_canon_needs_its_trigger():
    ctx = rizzo_context()
    ctx.siblings = [s for s in ctx.siblings
                    if s.role != "remedial_directive"]
    out = apply_canons(ctx, READINGS,
                       ["Canon-Remedial-Liberal"], DOM)
    assert out["selected"] is None


def test_expressio_unius_needs_an_exclusion_list():
    ctx = rizzo_context()
    ctx.excluded_scope = None
    out = apply_canons(ctx, READINGS,
                       ["Canon-Expressio-Unius"], DOM)
    assert out["rejected"] == {}
