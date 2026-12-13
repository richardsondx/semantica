"""Prompt 3: evidence-carrying interpretation bundles.

The fixtures are built from repo material only: the Rizzo
and Bell ExpressVu declared contexts, the lean-condition
example, and benchmark100 provisions. The tests check the
schema and its validator, the provenance graph, the clause
coverage check, the dependency engine, the completeness
checks, and the bundle CLI, including one challenge that
changes the result and one that does not.
"""
import copy
import json
from pathlib import Path

import pytest

from semantica.bundle import (BundleSection, ClauseDisposition,
                              Dependency, EvidenceSpan,
                              InterpretationBundle, Premise,
                              SourceClause, bundle_hash,
                              validate_bundle,
                              validate_bundle_data)
from semantica.bundle_fixtures import BUILDERS, all_bundles
from semantica.challenge import (compare_bundles,
                                 remove_premise,
                                 replace_reading)
from semantica.cli import main as cli_main
from semantica.completeness import assess_bundle, \
    completeness_report
from semantica.dependencies import analyze_dependencies
from semantica.provenance import coverage_report, \
    evidence_report
from semantica.sir import Domain, Expr

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "examples" / "interpretation-bundles"


def _fixture(bundle_id):
    return next(b for b in all_bundles()
                if b.interpretation_id == bundle_id)


def _copy(bundle):
    return InterpretationBundle.from_json(
        copy.deepcopy(bundle.to_json()))


# ------------------------------------------------------------ fixtures

def test_fixture_files_match_the_builders():
    for bundle in all_bundles():
        path = FIXTURE_DIR / f"{bundle.interpretation_id}.json"
        assert path.exists(), path
        on_disk = json.loads(path.read_text(encoding="utf-8"))
        assert on_disk == bundle.to_json(), bundle.interpretation_id


def test_every_worked_bundle_validates():
    for bundle in all_bundles():
        assert validate_bundle(bundle) == [], \
            bundle.interpretation_id
        assert validate_bundle_data(bundle.to_json()) == []


def test_every_worked_bundle_has_full_coverage():
    for bundle in all_bundles():
        report = coverage_report(bundle)
        assert report["complete"], \
            (bundle.interpretation_id, report["problems"])
        assert evidence_report(bundle)["problems"] == []


# ------------------------------------------------------------ validator

def test_validator_rejects_a_missing_required_field():
    data = _fixture("cea-s3-elector").to_json()
    del data["evidence_spans"]
    assert any("evidence_spans" in p
               for p in validate_bundle_data(data))


def test_validator_rejects_a_premise_with_no_kind():
    data = _fixture("cea-s3-elector").to_json()
    data["premises"][0]["kind"] = ""
    assert any("no kind" in p
               for p in validate_bundle_data(data))


def test_validator_rejects_an_unknown_premise_kind():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.premises[0].kind = "a good feeling"
    assert any("unknown kind" in p
               for p in validate_bundle(bundle))


def test_validator_rejects_a_fabricated_span():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.evidence_spans[0].text = "is a Martian citizen"
    assert any("does not match" in p
               for p in validate_bundle(bundle))


def test_validator_rejects_a_tampered_source_hash():
    data = _fixture("cea-s3-elector").to_json()
    data["sections"][0]["text"] = data["sections"][0]["text"] \
        .replace("18 years", "21 years")
    bundle = InterpretationBundle.from_json(data)
    assert any("source_hash" in p
               for p in validate_bundle(bundle))


def test_validator_rejects_a_resolved_dependency_with_no_target():
    bundle = _copy(_fixture("rizzo-1998"))
    bundle.dependencies[0].target_text = ""
    assert any("no target text" in p
               for p in validate_bundle(bundle))


def test_validator_rejects_an_expression_variable_with_no_domain():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.semantic_expression = Expr.and_(
        bundle.semantic_expression, Expr.var("resident"))
    assert any("resident" in p
               for p in validate_bundle(bundle))


# ------------------------------------------------------------ coverage

def test_coverage_fails_when_a_clause_has_no_disposition():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.dispositions = [
        d for d in bundle.dispositions
        if d.clause_id != "clause-elector-age"]
    report = coverage_report(bundle)
    assert not report["complete"]
    assert any("clause-elector-age" in p
               for p in report["problems"])
    # A vanished clause caps the bundle at insufficient.
    assert assess_bundle(bundle)["supported_scope"] == \
        "insufficient"


def test_coverage_fails_on_a_duplicate_disposition():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.dispositions.append(
        ClauseDisposition("clause-elector-age", "grounded",
                          span_ids=["span-elector-age"]))
    report = coverage_report(bundle)
    assert not report["complete"]
    assert any("2 dispositions" in p
               for p in report["problems"])


def test_coverage_reports_overlapping_grounded_clauses():
    bundle = _copy(_fixture("cea-s3-elector"))
    section = bundle.sections[0]
    start = section.text.index("Canadian citizen")
    bundle.clauses.append(SourceClause(
        "clause-overlap", section.id, start - 9,
        start + len("Canadian citizen"),
        section.text[start - 9:start + len("Canadian citizen")]))
    bundle.dispositions.append(ClauseDisposition(
        "clause-overlap", "grounded",
        span_ids=["span-elector-citizen"]))
    report = coverage_report(bundle)
    assert not report["complete"]
    assert any("overlap" in p for p in report["problems"])


def test_provenance_fails_when_a_leaf_has_no_origin():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.provenance = [link for link in bundle.provenance
                         if link["node"] != "expr/1"]
    report = evidence_report(bundle)
    assert any("expr/1" in p for p in report["problems"])


# ------------------------------------------------------------ dependency engine

def _mini_bundle(dependencies):
    text = "A person is liable under this section."
    section = BundleSection(id="mini", text=text,
                            role="primary")
    span = EvidenceSpan("span-mini", "mini", 0, len(text),
                        text, "direct source evidence")
    clause = SourceClause("clause-mini", "mini", 0, len(text),
                          text)
    return InterpretationBundle(
        interpretation_id="mini",
        source_document="declared test provision",
        source_version="test data", jurisdiction="test",
        effective_date="2020-01-01",
        sections=[section], evidence_spans=[span],
        clauses=[clause],
        dispositions=[ClauseDisposition(
            "clause-mini", "grounded", span_ids=["span-mini"])],
        semantic_expression=Expr.var("liable"),
        domain=Domain(variables={
            "liable": {"type": "bool",
                       "values": [False, True]}}),
        dependencies=dependencies,
        provenance=[{"node": "expr", "spans": ["span-mini"],
                     "rules": [], "premises": []}],
        verification_scope="whole-provision")


def test_dependency_cycle_is_a_finding_not_a_resolution():
    bundle = _mini_bundle([
        Dependency("dep-a", "mini", "node-b", "section",
                   "plain", status="resolved",
                   target_text="carried text"),
        Dependency("dep-b", "node-b", "mini", "section",
                   "plain", status="resolved",
                   target_text="carried text"),
    ])
    report = analyze_dependencies(bundle)
    assert report["cycles"] == [["mini", "node-b"]]
    assert report["statuses"]["dep-a"]["effective_status"] \
        == "circular"
    assert any(f["kind"] == "circular dependency"
               for f in report["findings"])
    assert "dep-a" in report["whole_provision_blockers"]


def test_conflicting_priority_is_a_finding_not_a_resolution():
    bundle = _mini_bundle([
        Dependency("dep-sub", "mini", "other", "exception",
                   "subject to", status="resolved",
                   target_text="carried text"),
        Dependency("dep-nw", "mini", "other", "section",
                   "notwithstanding", status="resolved",
                   target_text="carried text"),
    ])
    report = analyze_dependencies(bundle)
    assert report["statuses"]["dep-sub"]["effective_status"] \
        == "conflicting"
    assert any(f["kind"] == "conflicting priority"
               for f in report["findings"])
    governs = {(g["governor"], g["governed"])
               for g in report["graph"]["governs"]}
    assert governs == {("other", "mini"), ("mini", "other")}


def test_nested_dependency_chain_reports_each_link():
    bundle = _mini_bundle([
        Dependency("dep-mid", "mini", "middle", "section",
                   "nested reference", status="resolved",
                   target_text="carried text"),
        Dependency("dep-leaf", "middle", "leaf", "section",
                   "plain", status="unresolved"),
    ])
    report = analyze_dependencies(bundle)
    assert report["statuses"]["dep-mid"]["effective_status"] \
        == "resolved"
    assert report["statuses"]["dep-leaf"]["effective_status"] \
        == "unresolved"
    assert report["whole_provision_blockers"] == ["dep-leaf"]


# ------------------------------------------------------------ s.320.14

def test_cc_s320_14_whole_provision_claim_is_insufficient():
    bundle = _fixture("cc-s320.14")
    a = assess_bundle(bundle)
    assert a["claimed_scope"] == "whole-provision"
    assert a["supported_scope"] == "local-condition"
    assert a["scope_result"] == "INSUFFICIENT"
    checks = {f["check"] for f in a["completeness"]["findings"]}
    assert "unresolved external dependency" in checks
    assert "omitted exception guard" in checks
    dep = a["dependencies"]["statuses"]["dep-cc-subsection-5"]
    assert dep["effective_status"] == "unresolved"
    assert dep["reference_form"] == "subject to"


def test_cc_s320_14_local_model_replays_against_a_declared_guard():
    # The same replay the integrity suite runs: with a
    # reviewer-declared paraphrase of subsection (5), the
    # bare local model is refuted and the guarded model is
    # verified. The bundle itself carries no such paraphrase;
    # its dependency stays unresolved.
    from semantica.priority import check_linked_exception
    entry = next(p for p in json.loads(
        (ROOT / "benchmark100" / "provisions100.json")
        .read_text(encoding="utf-8"))["provisions"]
        if p["id"] == "cc-s320.14")
    target = ("Post-operation consumption, no reasonable "
              "expectation of sampling, and consistent "
              "concentration evidence.")
    guard = ("post_consumption ∧ unexpected_sampling "
             "∧ consistent_evidence")
    args = (entry["text_en"], "subsection (5)", target, guard)
    local = entry["faithful_model"]
    assert check_linked_exception(*args, local).state == \
        "REFUTED"
    assert check_linked_exception(
        *args, f"({local}) ∧ ¬({guard})").state == "VERIFIED"


def test_ita_s162_local_claim_is_supported_and_no_more():
    a = assess_bundle(_fixture("ita-s162"))
    assert a["claimed_scope"] == "local-condition"
    assert a["supported_scope"] == "local-condition"
    assert a["scope_result"] == "SUPPORTED"
    assert a["dependencies"]["whole_provision_blockers"] == \
        ["dep-ita-150-3"]


# ------------------------------------------------------------ completeness

def test_completeness_flags_an_unsupported_quantity():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.quantities[0].span_id = ""
    report = completeness_report(bundle)
    assert any(f["check"] == "unsupported quantity"
               for f in report["findings"])


def test_completeness_flags_an_unjustified_assumption():
    bundle = _copy(_fixture("cea-s3-elector"))
    bundle.premises.append(Premise(
        "premise-extra", "The reader assumes the registry "
        "is complete.", "user-supplied assumption"))
    report = completeness_report(bundle)
    assert any(f["check"] == "unjustified assumption"
               and f["item"] == "premise-extra"
               for f in report["findings"])


def test_completeness_flags_an_entirely_opaque_bundle():
    bundle = _mini_bundle([])
    bundle.opaque_predicates = ["liable"]
    report = completeness_report(bundle)
    assert any(f["check"] == "entirely opaque interpretation"
               for f in report["findings"])
    assert assess_bundle(bundle)["supported_scope"] == \
        "insufficient"


def test_completeness_flags_a_late_authority():
    bundle = _copy(_fixture("rizzo-1998"))
    bundle.effective_date = "1996-06-01"
    report = completeness_report(bundle)
    assert any(f["check"] == "incompatible effective dates"
               and f["item"] == "rizzo-scc-1998"
               for f in report["findings"])


def test_assessment_is_deterministic():
    bundle = _fixture("rizzo-1998")
    first = json.dumps(assess_bundle(bundle), sort_keys=True,
                       default=str)
    second = json.dumps(assess_bundle(bundle), sort_keys=True,
                        default=str)
    assert first == second


# ------------------------------------------------------------ challenge

def test_remove_premise_changes_the_rizzo_result():
    bundle = _fixture("rizzo-1998")
    result = remove_premise(bundle, "premise-rizzo-scc")
    assert result["removed_items"] == ["rizzo-scc-1998"]
    assert result["before"]["conclusion"][
        "governing_reading"] == "SCC-contextual"
    after = result["after"]["conclusion"]
    assert after["governing_reading"] == "ONCA-narrow"
    assert after["expression_matches_governing"] is True


def test_remove_premise_can_leave_the_result_unchanged():
    bundle = _fixture("rizzo-1998")
    result = remove_premise(bundle, "premise-rizzo-ia10")
    assert result["removed_items"] == \
        ["canon-remedial-liberal"]
    before, after = result["before"], result["after"]
    assert after["conclusion"]["governing_reading"] == \
        before["conclusion"]["governing_reading"] == \
        "SCC-contextual"
    assert after["supported_scope"] == \
        before["supported_scope"] == "whole-provision"


def test_remove_premise_never_removes_a_dependency():
    bundle = _fixture("cc-s320.14")
    result = remove_premise(bundle, "premise-cc-subsection-5")
    assert result["removed_items"] == []
    after = result["after"]
    assert after["dependencies"]["statuses"][
        "dep-cc-subsection-5"]["effective_status"] == \
        "unresolved"
    assert after["scope_result"] == "INSUFFICIENT"


def test_challenge_never_mutates_the_original_bundle():
    bundle = _fixture("rizzo-1998")
    before_hash = bundle_hash(bundle)
    remove_premise(bundle, "premise-rizzo-scc")
    other = _copy(bundle)
    other.interpretation_id = "reading-scc-contextual"
    replace_reading(bundle, other)
    assert bundle_hash(bundle) == before_hash


def test_replace_reading_promotes_a_declared_competing_reading():
    bundle = _fixture("rizzo-1998")
    other = _copy(bundle)
    other.interpretation_id = "reading-scc-contextual"
    result = replace_reading(bundle, other)
    after = result["after"]["conclusion"]
    assert after["expression_reading"] == "SCC-contextual"
    assert after["expression_matches_governing"] is True
    # The displaced literal reading still disagrees with the
    # promoted one; the disagreement now runs the other way.
    assert after["readings_agree"] is False
    assert [d["reading"] for d in after["disagreements"]] == \
        ["ONCA-narrow"]


def test_replace_reading_rejects_an_unrelated_bundle():
    with pytest.raises(ValueError):
        replace_reading(_fixture("rizzo-1998"),
                        _fixture("bell-expressvu-2002"))


def test_compare_reports_agreements_and_disagreements():
    rizzo = _fixture("rizzo-1998")
    same = compare_bundles(rizzo, _copy(rizzo))
    assert same["disagreements"] == []
    assert any("same semantic expression" in item
               for item in same["agreements"])
    other = compare_bundles(rizzo,
                            _fixture("bell-expressvu-2002"))
    assert any("different source" in item
               for item in other["disagreements"])


# ------------------------------------------------------------ CLI

def _write(tmp_path, bundle):
    path = tmp_path / f"{bundle.interpretation_id}.json"
    path.write_text(json.dumps(bundle.to_json(), indent=2),
                    encoding="utf-8")
    return str(path)


def test_cli_bundle_validate_and_explain(tmp_path, capsys):
    path = _write(tmp_path, _fixture("cea-s3-elector"))
    assert cli_main(["bundle", "validate", path]) == 0
    assert "BUNDLE VALID" in capsys.readouterr().out
    assert cli_main(["bundle", "explain", path]) == 0
    out = capsys.readouterr().out
    assert "cea-s3-elector" in out
    assert "Supported scope: whole-provision" in out


def test_cli_bundle_explain_cc_is_insufficient(tmp_path,
                                                capsys):
    path = _write(tmp_path, _fixture("cc-s320.14"))
    assert cli_main(["bundle", "explain", path]) == 2
    out = capsys.readouterr().out
    assert "INSUFFICIENT" in out
    assert "dep-cc-subsection-5" in out


def test_cli_bundle_evidence_and_dependencies(tmp_path,
                                                capsys):
    path = _write(tmp_path, _fixture("cc-s320.14"))
    assert cli_main(["bundle", "evidence", path,
                     "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["coverage"]["complete"]
    assert cli_main(["bundle", "dependencies", path]) == 0
    out = capsys.readouterr().out
    assert "dep-cc-subsection-5" in out
    assert "Whole-provision scope blocked by" in out


def test_cli_bundle_challenge_remove_premise(tmp_path,
                                             capsys):
    path = _write(tmp_path, _fixture("rizzo-1998"))
    original = Path(path).read_text(encoding="utf-8")
    code = cli_main(["bundle", "challenge", path,
                     "--remove-premise", "premise-rizzo-scc"])
    out = capsys.readouterr().out
    assert code == 0
    assert "governing reading SCC-contextual" in out
    assert "governing reading ONCA-narrow" in out
    assert Path(path).read_text(encoding="utf-8") == original


def test_cli_bundle_challenge_replace_reading(tmp_path,
                                              capsys):
    bundle = _fixture("rizzo-1998")
    path = _write(tmp_path, bundle)
    other = _copy(bundle)
    other.interpretation_id = "reading-scc-contextual"
    other_file = tmp_path / "reading-scc-contextual.json"
    other_file.write_text(json.dumps(other.to_json()),
                          encoding="utf-8")
    code = cli_main(["bundle", "challenge", path,
                     "--replace-reading", str(other_file)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Reading adopted: SCC-contextual" in out


def test_cli_bundle_challenge_unknown_premise(tmp_path,
                                              capsys):
    path = _write(tmp_path, _fixture("rizzo-1998"))
    code = cli_main(["bundle", "challenge", path,
                     "--remove-premise", "premise-nope"])
    out = capsys.readouterr().out
    assert code == 2
    assert "CHALLENGE INVALID" in out


def test_cli_bundle_compare(tmp_path, capsys):
    a = _write(tmp_path, _fixture("rizzo-1998"))
    b = _write(tmp_path, _fixture("bell-expressvu-2002"))
    assert cli_main(["bundle", "compare", a, b]) == 1
    out = capsys.readouterr().out
    assert "Disagreements:" in out
    assert cli_main(["bundle", "compare", a, a]) == 0
