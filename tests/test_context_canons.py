"""Statutory context bundles and the two Rizzo canons.

The context is declared data: verbatim section texts, URIs,
hashes. The canons are declared rules over that data. With
no context or no canons, the Rizzo readings stay undecided;
with the context and both canons, the contextual reading is
selected and the narrow reading is rejected with a reason.
Tampering with a sibling section breaks certificate
verification.
"""
from semantica.agency import (direct_employer_act,
                              employer_linked_involuntary_loss)
from semantica.canons import apply_canons
from semantica.context import ContextSection, StatutoryContext

ESA_PHRASE = "terminated by an employer"
INTERPRETATION_ACT_S10 = (
    "Every Act shall be deemed remedial, and shall receive "
    "such fair, large and liberal construction and "
    "interpretation as will best ensure the attainment of "
    "the object of the Act according to its true intent, "
    "meaning and spirit.")


def rizzo_context():
    return StatutoryContext(
        primary=ContextSection(
            id="esa-s40", text=ESA_PHRASE,
            uri="https://www.ontario.ca/laws/statute/90e14",
            role="primary"),
        siblings=[
            ContextSection(
                id="esa-exclusions",
                text=("The exclusion categories enumerated in "
                      "the Act and its regulations: an employee "
                      "who quits, an employee guilty of wilful "
                      "misconduct, and frustration of contract."),
                uri="https://www.ontario.ca/laws/statute/90e14",
                role="exclusions"),
            ContextSection(
                id="interpretation-act-s10",
                text=INTERPRETATION_ACT_S10,
                uri="https://www.ontario.ca/laws/statute/90i11",
                role="remedial_directive"),
        ],
        exclusions_declared=frozenset(
            {"employee_quit", "willful_misconduct",
             "frustration"}))


READINGS = None


def readings():
    return {"ONCA-narrow": direct_employer_act(),
            "SCC-contextual": employer_linked_involuntary_loss()}


def test_context_hashes_are_stable_and_checkable():
    ctx = rizzo_context()
    assert ctx.validation_problems() == [] or ctx.pinned_hashes
    again = StatutoryContext.from_json(ctx.to_json())
    assert again.validation_problems() == []
    assert again.hashes() == ctx.hashes()


def test_tampered_sibling_fails_validation():
    ctx = rizzo_context()
    data = ctx.to_json()
    data["siblings"][0]["text"] = data["siblings"][0]["text"] \
        .replace("quits", "is dismissed")
    bad = StatutoryContext.from_json(data)
    assert bad.validation_problems() != []


def test_canons_off_selects_nothing():
    out = apply_canons(rizzo_context(), readings(), [])
    assert out["selected"] is None
    assert out["applied"] == []


def test_expressio_unius_rejects_the_narrow_reading():
    out = apply_canons(rizzo_context(), readings(),
                       ["Canon-Expressio-Unius"])
    assert "ONCA-narrow" in out["rejected"]
    assert "bankruptcy_order" in out["rejected"]["ONCA-narrow"]
    assert "SCC-contextual" in out["survivors"]


def test_both_canons_select_the_contextual_reading():
    out = apply_canons(rizzo_context(), readings(),
                       ["Canon-Expressio-Unius",
                        "Canon-Remedial-Liberal"])
    assert out["selected"] == "SCC-contextual"
    assert out["applied"] == ["Canon-Expressio-Unius",
                              "Canon-Remedial-Liberal"]


def test_remedial_canon_needs_its_trigger():
    ctx = rizzo_context()
    ctx.siblings = [s for s in ctx.siblings
                    if s.role != "remedial_directive"]
    out = apply_canons(ctx, readings(),
                       ["Canon-Remedial-Liberal"])
    assert out["selected"] is None


def test_expressio_unius_needs_an_exclusion_list():
    ctx = rizzo_context()
    ctx.exclusions_declared = frozenset()
    out = apply_canons(ctx, readings(),
                       ["Canon-Expressio-Unius"])
    assert out["rejected"] == {}
