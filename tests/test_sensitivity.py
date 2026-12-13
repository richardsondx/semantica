"""Prompt 6: interpretation sensitivity analysis.

The engine measures how fragile a bundle's conclusion is.
These tests pin the behaviours the programme requires:
variants rest on declared bases only and carry honest
labels; witnesses are found inside the declared domain
and the search states its scope; premise operations run
on copies and never mutate the original; canon and
precedent conflicts are findings; temporal results use
declared dates only; certificates reproduce byte for
byte.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sensitivity"))

import run_sensitivity  # noqa: E402

from semantica.bundle import (CanonEntry, InterpretationBundle,  # noqa: E402
                              Premise, bundle_hash)
from semantica.bundle_fixtures import all_bundles  # noqa: E402
from semantica.sensitivity import (KIND_LADDER,  # noqa: E402
                                   analyze_bundle,
                                   certificate_bytes,
                                   find_witness,
                                   generate_variants,
                                   load_declared_variants)
from semantica.sir import Expr  # noqa: E402

DECLARED = load_declared_variants()
CERTS = {b.interpretation_id: analyze_bundle(b, DECLARED)
         for b in all_bundles()}


def _cert(bundle_id):
    return CERTS[bundle_id]


def _op(cert, premise_id, operation):
    for entry in cert["premise_sensitivity"]:
        if entry["premise"] == premise_id:
            for op in entry["operations"]:
                if op["operation"] == operation:
                    return op
    raise AssertionError(f"no {operation} for {premise_id}")


# ------------------------------------------------------------ variants

def test_rizzo_variant_rests_on_the_precedent():
    variants = _cert("rizzo-1998")["variants"]
    by_id = {v["id"]: v for v in variants}
    v = by_id["variant-reading-scc-contextual"]
    assert v["dimension"] == "precedent selection"
    assert v["evidence_label"] == "evidence-supported"
    assert "rizzo-scc-1998" in v["basis"]


def test_bell_variant_rests_on_the_precedent():
    variants = _cert("bell-expressvu-2002")["variants"]
    v = next(v for v in variants
             if v["id"] == "variant-reading-scc-scheme")
    assert v["dimension"] == "precedent selection"
    assert v["evidence_label"] == "evidence-supported"


def test_cc_exception_variant_is_speculative_and_named_as_paraphrase():
    variants = _cert("cc-s320.14")["variants"]
    assert len(variants) == 1
    v = variants[0]
    assert v["dimension"] == "exception priority"
    assert v["evidence_label"] == "speculative"
    assert "paraphrase" in v["basis"]


def test_bundles_without_declared_alternatives_have_no_variants():
    assert _cert("cea-s3-elector")["variants"] == []
    assert _cert("ita-s162")["variants"] == []


def test_declared_variant_without_a_basis_is_rejected(tmp_path):
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"entries": [{
        "interpretation_id": "x", "id": "v", "dimension": "d",
        "name": "n", "evidence_label": "speculative",
        "basis": "", "guard_model": "a",
        "guard_variables": ["a"]}]}), encoding="utf-8")
    try:
        load_declared_variants(path)
    except ValueError:
        return
    raise AssertionError("a basis-free variant was accepted")


# ------------------------------------------------------------ witnesses

def test_rizzo_witness_separates_the_two_readings():
    witnesses = _cert("rizzo-1998")["witnesses"]
    pair = next(w for w in witnesses
                if w["a"] == "baseline"
                and w["b"] == "variant-reading-scc-contextual")
    assert pair["separated"] is True
    assert pair["kind"] == "evaluation"
    assert pair["worlds_searched"] == 20
    assert pair["smallest_world"] == {
        "direct_agent": "employee",
        "termination_cause": "bankruptcy_order"}
    assert "declared domain" in pair["scope"]


def test_cc_witness_separates_only_where_the_guard_holds():
    witnesses = _cert("cc-s320.14")["witnesses"]
    assert len(witnesses) == 1
    pair = witnesses[0]
    assert pair["separated"] is True
    world = pair["smallest_world"]
    assert world["post_consumption"] is True
    assert world["blood_alcohol_concentration"] == 80


def test_identical_expressions_do_not_separate():
    witnesses = _cert("rizzo-1998")["witnesses"]
    pair = next(w for w in witnesses
                if w["a"] == "variant-reading-scc-contextual")
    assert pair["separated"] is False
    assert "agree on every world in the declared domain" \
        in pair["note"]


def test_force_difference_separates_structurally():
    from semantica.sir import Domain
    domain = Domain(variables={
        "age": {"type": "int", "values": [17, 18]}})
    a = Expr.modal("obligation", Expr.compare("age", ">=", 18))
    b = Expr.modal("permission", Expr.compare("age", ">=", 18))
    found = find_witness(a, b, domain)
    assert found["separated"] is True
    assert found["kind"] == "deontic force"


def test_equivalent_expressions_do_not_separate():
    from semantica.sir import Domain
    domain = Domain(variables={
        "age": {"type": "int", "values": [17, 18, 19]}})
    a = Expr.compare("age", ">=", 18)
    b = Expr.compare("age", ">", 17)
    found = find_witness(a, b, domain)
    assert found["separated"] is False
    assert found["worlds_searched"] == 3


# ------------------------------------------------------------ premises

def test_rizzo_scc_premise_controls_the_conclusion():
    cert = _cert("rizzo-1998")
    assert cert["premise_ranking"][0]["premise"] == \
        "premise-rizzo-scc"
    assert cert["premise_ranking"][0][
        "removal_effect_level"] == 3
    op = _op(cert, "premise-rizzo-scc", "remove")
    assert op["after"]["governing_reading"] == "ONCA-narrow"
    assert "rizzo-scc-1998" in op["removed_items"]


def test_bell_scc_premise_controls_the_conclusion():
    cert = _cert("bell-expressvu-2002")
    assert cert["premise_ranking"][0]["premise"] == \
        "premise-bell-scc"
    op = _op(cert, "premise-bell-scc", "remove")
    assert op["after"]["governing_reading"] == \
        "BCCA-broad-lawful"


def test_removing_the_other_premises_moves_nothing_in_rizzo():
    cert = _cert("rizzo-1998")
    for pid in ("premise-rizzo-literal", "premise-rizzo-onca",
                "premise-rizzo-ia10"):
        op = _op(cert, pid, "remove")
        assert op["effect_level"] == 0, pid


def test_replace_uses_the_declared_alternative():
    cert = _cert("rizzo-1998")
    op = _op(cert, "premise-rizzo-scc", "replace")
    assert op["applicable"] is True
    assert op["alternative_premise"] == "premise-rizzo-onca"
    assert op["after"]["governing_reading"] == "ONCA-narrow"


def test_replace_without_a_declared_alternative_is_not_applicable():
    cert = _cert("cea-s3-elector")
    op = _op(cert, "premise-elector-lean", "replace")
    assert op["applicable"] is False
    assert "no alternative" in op["reason"] or \
        "declares no" in op["reason"]


def test_weaken_and_strengthen_move_one_ladder_step():
    cert = _cert("rizzo-1998")
    op = _op(cert, "premise-rizzo-scc", "weaken")
    assert op["applicable"] is True
    assert op["new_kind"] == "trusted external fact"
    op = _op(cert, "premise-rizzo-scc", "strengthen")
    assert op["new_kind"] == "direct source evidence"
    op = _op(cert, "premise-rizzo-ia10", "strengthen")
    assert op["applicable"] is False


def test_weaken_to_an_unresolved_question_drops_what_it_carried():
    bundle = next(b for b in all_bundles()
                  if b.interpretation_id == "cea-s3-elector")
    changed = InterpretationBundle.from_json(bundle.to_json())
    changed.interpretive_canons.append(
        CanonEntry("canon-test", "Canon-Test"))
    changed.premises.append(Premise(
        "premise-test-assumption", "A test assumption.",
        "user-supplied assumption",
        justification="declared for this test",
        supports=["canon-test"]))
    cert = analyze_bundle(changed, DECLARED)
    op = _op(cert, "premise-test-assumption", "weaken")
    assert op["applicable"] is True
    assert op["new_kind"] == "unresolved question"
    assert op["removed_items"] == ["canon-test"]
    # The copy under analysis carried the canon; the
    # original fixture bundle never did.
    assert bundle.interpretive_canons == []


def test_kind_ladder_covers_exactly_the_premise_kinds():
    from semantica.bundle import PREMISE_KINDS
    assert set(KIND_LADDER) == set(PREMISE_KINDS)
    assert KIND_LADDER[0] == "direct source evidence"
    assert KIND_LADDER[-1] == "unresolved question"


def test_the_original_bundles_are_never_mutated():
    for bundle in all_bundles():
        before = bundle_hash(bundle)
        analyze_bundle(bundle, DECLARED)
        assert bundle_hash(bundle) == before


# ------------------------------------------------------------ canons

def test_rizzo_canon_removal_unselects():
    canons = _cert("rizzo-1998")["canon_sensitivity"]
    assert canons["applicable"] is True
    assert canons["declared_set"]["selected"] == \
        "SCC-contextual"
    assert canons["each_alone"]["Canon-Remedial-Liberal"][
        "selected"] == "SCC-contextual"
    assert canons["each_removed"]["Canon-Remedial-Liberal"][
        "selected"] is None
    assert canons["conflicts"] == []


def test_bell_canon_sweep_selects_the_scheme_reading():
    canons = _cert("bell-expressvu-2002")[
        "canon_sensitivity"]
    assert canons["each_alone"]["Canon-Statutory-Scheme"][
        "selected"] == "SCC-scheme-licensed"
    assert canons["each_alone"]["Canon-Statutory-Scheme"][
        "rejected"] == ["BCCA-broad-lawful"]


def test_canon_sensitivity_not_applicable_without_canons():
    canons = _cert("cea-s3-elector")["canon_sensitivity"]
    assert canons["applicable"] is False


# ------------------------------------------------------------ precedents

def test_rizzo_precedent_removal_and_replacement():
    prec = _cert("rizzo-1998")["precedent_sensitivity"]
    removals = {r["node"]: r for r in prec["removals"]}
    assert removals["onca-1995"]["effect_level"] == 0
    assert removals["rizzo-scc-1998"]["effect_level"] == 3
    assert len(prec["replacements"]) == 1
    rep = prec["replacements"][0]
    assert rep["alternative_node"] == "onca-1995"
    assert rep["after"]["governing_reading"] == \
        "ONCA-narrow"


def test_precedent_disagreement_is_a_finding_with_both_outcomes():
    for bundle_id in ("rizzo-1998", "bell-expressvu-2002"):
        conflicts = _cert(bundle_id)["conflicts"]
        finding = next(c for c in conflicts
                       if c["kind"] == "precedent disagreement")
        assert len(set(finding["outcomes"].values())) == 2
        assert finding["resolution_at_bundle_date"] is not None


# ------------------------------------------------------------ temporal

def test_rizzo_temporal_change_point_is_the_scc_date():
    temporal = _cert("rizzo-1998")["temporal_sensitivity"]
    assert temporal["applicable"] is True
    points = {p["date"]: p["governing_reading"]
              for p in temporal["points"]}
    assert points == {"1995-01-01": None,
                      "1998-01-22": "SCC-contextual"}
    assert temporal["change_points"] == ["1998-01-22"]


def test_bell_temporal_change_point_is_the_scc_date():
    temporal = _cert("bell-expressvu-2002")[
        "temporal_sensitivity"]
    assert temporal["change_points"] == ["2002-04-26"]


def test_temporal_not_applicable_without_declared_dates():
    for bundle_id in ("cea-s3-elector", "ita-s162",
                      "cc-s320.14"):
        temporal = _cert(bundle_id)["temporal_sensitivity"]
        assert temporal["applicable"] is False, bundle_id
        assert "no temporal data is invented" \
            in temporal["reason"]


# ------------------------------------------------------------ classification

def test_classifications_of_the_worked_bundles():
    assert _cert("rizzo-1998")[
        "stability_classification"] == "contradicted"
    assert _cert("bell-expressvu-2002")[
        "stability_classification"] == "contradicted"
    assert _cert("cea-s3-elector")[
        "stability_classification"] == "robust"
    assert _cert("ita-s162")[
        "stability_classification"] == "robust"
    assert _cert("cc-s320.14")[
        "stability_classification"] == "underdetermined"


def test_cc_gaps_name_the_unresolved_exception():
    gaps = _cert("cc-s320.14")["evidence_gaps"]
    kinds = {(g["kind"], g["item"]) for g in gaps}
    assert ("unresolved dependency",
            "dep-cc-subsection-5") in kinds
    assert ("unresolved premise",
            "premise-cc-subsection-5") in kinds
    assert _cert("cc-s320.14")[
        "unresolved_dependencies"] == ["dep-cc-subsection-5"]


# ------------------------------------------------------------ certificates

def test_certificates_reproduce_byte_for_byte():
    first = run_sensitivity.build_certificates()
    second = run_sensitivity.build_certificates()
    assert [certificate_bytes(c) for c in first] == \
        [certificate_bytes(c) for c in second]
    assert [c["certificate_id"] for c in first] == \
        [c["certificate_id"] for c in second]


def test_certificates_from_json_loaded_bundles_match():
    for bundle in all_bundles():
        loaded = InterpretationBundle.from_json(
            json.loads(json.dumps(bundle.to_json())))
        cert = analyze_bundle(loaded, DECLARED)
        assert cert["certificate_id"] == \
            CERTS[bundle.interpretation_id]["certificate_id"]


def test_recorded_certificates_match_a_fresh_run():
    cert_dir = ROOT / "sensitivity" / "certificates"
    for cert in run_sensitivity.build_certificates():
        path = cert_dir / \
            f"{cert['interpretation_id']}.json"
        assert path.read_bytes() == \
            certificate_bytes(cert), path


def test_recorded_report_matches_a_fresh_generation():
    certificates = run_sensitivity.build_certificates()
    report = run_sensitivity.render_report(certificates)
    recorded = (ROOT / "sensitivity" / "RESULTS.md") \
        .read_text(encoding="utf-8")
    assert report == recorded


def test_certificate_scope_states_the_declared_material_only():
    for cert in CERTS.values():
        assert "declared domain" in \
            cert["verification_scope"]
        assert cert["certificate_version"] == \
            "sensitivity-certificate/1"


def test_variant_generation_is_data_driven():
    bundle = next(b for b in all_bundles()
                  if b.interpretation_id == "cc-s320.14")
    assert generate_variants(bundle, ()) == []
    variants = generate_variants(bundle, DECLARED)
    assert [v["id"] for v in variants] == \
        ["variant-cc-subsection-5-guard"]
