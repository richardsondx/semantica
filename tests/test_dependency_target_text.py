"""Regression tests for the target text standard.

Prompt 7 finding M1: a dependency declared resolved with a
target text of a single space, a newline, or one character
upgraded the Criminal Code s.320.14 bundle from
INSUFFICIENT to SUPPORTED at whole-provision scope, because
the guard tested the target text for non-emptiness only.
The standard now lives in
semantica.dependencies.target_text_defect: real content, no
placeholder, and equality with the target section's text
where the bundle carries that section. These tests pin the
standard and the assessment it protects.
"""
import copy

from semantica.bundle import InterpretationBundle, \
    validate_bundle
from semantica.bundle_fixtures import all_bundles
from semantica.completeness import assess_bundle
from semantica.dependencies import analyze_dependencies, \
    target_text_defect


def _fixture(bundle_id):
    return next(b for b in all_bundles()
                if b.interpretation_id == bundle_id)


def _copy(bundle):
    return InterpretationBundle.from_json(
        copy.deepcopy(bundle.to_json()))


def _s320_with_target_text(text):
    bundle = _copy(_fixture("cc-s320.14"))
    dep = bundle.dependencies[0]
    assert dep.id == "dep-cc-subsection-5"
    dep.status = "resolved"
    dep.target_text = text
    return bundle, dep


def test_whitespace_target_text_does_not_resolve():
    for fake in (" ", "\n", "\t \n", "   "):
        bundle, dep = _s320_with_target_text(fake)
        assert target_text_defect(bundle, dep) is not None
        assert any(dep.id in p
                   for p in validate_bundle(bundle))
        analysis = analyze_dependencies(bundle)
        assert analysis["statuses"][dep.id][
            "effective_status"] == "unresolved"
        after = assess_bundle(bundle)
        assert after["scope_result"] == "INSUFFICIENT"
        assert after["supported_scope"] == "local-condition"


def test_single_character_target_text_does_not_resolve():
    bundle, dep = _s320_with_target_text("x")
    assert target_text_defect(bundle, dep) is not None
    analysis = analyze_dependencies(bundle)
    assert analysis["statuses"][dep.id][
        "effective_status"] == "unresolved"
    assert assess_bundle(bundle)["scope_result"] == \
        "INSUFFICIENT"


def test_placeholder_target_text_does_not_resolve():
    for fake in ("TBD", "placeholder", "see above", "n/a",
                 "to do"):
        bundle, dep = _s320_with_target_text(fake)
        defect = target_text_defect(bundle, dep)
        assert defect is not None, fake
        analysis = analyze_dependencies(bundle)
        assert analysis["statuses"][dep.id][
            "effective_status"] == "unresolved", fake


def test_slight_target_text_does_not_resolve():
    for fake in ("short", "a b", "one word"):
        bundle, dep = _s320_with_target_text(fake)
        assert target_text_defect(bundle, dep) is not None, \
            fake


def test_target_text_must_match_a_carried_target_section():
    bundle = _copy(_fixture("rizzo-1998"))
    dep = bundle.dependencies[0]
    assert dep.status == "resolved"
    assert target_text_defect(bundle, dep) is None
    dep.target_text = dep.target_text.replace(
        "frustration of contract", "a rewritten ending")
    defect = target_text_defect(bundle, dep)
    assert defect is not None
    assert "differs from the text of the target section" \
        in defect
    assert any("differs from the text" in p
               for p in validate_bundle(bundle))
    analysis = analyze_dependencies(bundle)
    assert analysis["statuses"][dep.id][
        "effective_status"] == "unresolved"


def test_genuine_bundles_assess_exactly_as_before():
    for bundle in all_bundles():
        assert validate_bundle(bundle) == [], \
            bundle.interpretation_id
        for dep in bundle.dependencies:
            if dep.status == "resolved":
                assert target_text_defect(bundle, dep) \
                    is None, dep.id
    s320 = assess_bundle(_fixture("cc-s320.14"))
    assert s320["scope_result"] == "INSUFFICIENT"
    assert s320["supported_scope"] == "local-condition"
    for bid in ("rizzo-1998", "bell-expressvu-2002"):
        a = assess_bundle(_fixture(bid))
        assert a["scope_result"] == "SUPPORTED", bid
        assert a["supported_scope"] == "whole-provision", bid
