"""Prompt 4: independent semantic ground truth machinery.

The machinery must make it impossible, in code, to present
an unreviewed case as reviewed. These tests build reviewer
records and formalizations inside the test only. They write
nothing to the corpus files, and no test record is a review
of a real case by a real person.
"""
import json
from pathlib import Path

import pytest

from semantica.review import (
    PROTOCOL_VERSION,
    BlindAssignment,
    IndependentFormalization,
    ReviewStore,
    ReviewerRecord,
)
from semantica.taxonomy import AdjudicationRecord

ROOT = Path(__file__).resolve().parents[1]
SCLB = ROOT / "benchmark_sclb"


def _reviewer(rid="rev-a", role="domain", **kw):
    base = dict(
        reviewer_id=rid, role=role,
        qualifications="recorded test qualifications",
        conflicts=[], conflicts_declared=True,
        languages=["en"], recorded_at="2026-12-13",
        recorded_by="test",
    )
    base.update(kw)
    return ReviewerRecord(**base)


def _assignment(aid="asg-1", case="sclb-003", rid="rev-a", **kw):
    base = dict(assignment_id=aid, case_id=case, reviewer_id=rid,
                assigned_at="2026-12-13")
    base.update(kw)
    return BlindAssignment(**base)


def _formalization(case="sclb-003", rid="rev-a", aid="asg-1", **kw):
    base = dict(
        case_id=case, reviewer_id=rid, assignment_id=aid,
        reading="reading-one", formalization="a ∧ b",
        expected_state="VERIFIED", recorded_at="2026-12-13",
        blind_attestation=True,
    )
    base.update(kw)
    return IndependentFormalization(**base)


def _store_with_two_reviewers():
    store = ReviewStore(holdout_ids={"sclb-007"})
    store.add_reviewer(_reviewer("rev-a"))
    store.add_reviewer(_reviewer("rev-b"))
    store.assign(_assignment("asg-1", rid="rev-a"))
    store.assign(_assignment("asg-2", rid="rev-b"))
    return store


# -- reviewer records ------------------------------------------------


def test_reviewer_record_needs_qualifications_and_conflict_declaration():
    with pytest.raises(ValueError):
        ReviewStore().add_reviewer(_reviewer(qualifications=" "))
    with pytest.raises(ValueError):
        ReviewStore().add_reviewer(_reviewer(conflicts_declared=False))
    with pytest.raises(ValueError):
        ReviewStore().add_reviewer(_reviewer(role="invented-role"))


def test_store_starts_empty_and_reports_nothing_reviewed():
    store = ReviewStore()
    assert store.case_state("sclb-003") == "unreviewed"
    assert store.reviewed_case_ids() == []
    stats = store.agreement_statistics()
    assert stats["measurable"] is False
    assert stats["rate"] is None


# -- the reviewed gate -----------------------------------------------


def test_one_formalization_does_not_make_a_case_reviewed():
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    assert store.case_state("sclb-003") == "awaiting_review"
    assert store.reviewed_case_ids() == []


def test_the_same_reviewer_twice_does_not_make_a_case_reviewed():
    store = ReviewStore()
    store.add_reviewer(_reviewer("rev-a"))
    store.assign(_assignment("asg-1", rid="rev-a"))
    store.add_formalization(_formalization())
    with pytest.raises(ValueError):
        store.add_formalization(_formalization(aid="asg-1"))
    assert store.case_state("sclb-003") == "awaiting_review"


def test_two_domain_reviewers_make_a_case_reviewed():
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    store.add_formalization(_formalization(rid="rev-b", aid="asg-2"))
    assert store.case_state("sclb-003") == "reviewed"
    assert store.reviewed_case_ids() == ["sclb-003"]


def test_a_formal_methods_reviewer_does_not_count_as_domain():
    store = ReviewStore()
    store.add_reviewer(_reviewer("rev-a"))
    store.add_reviewer(_reviewer("rev-fm", role="formal_methods"))
    store.assign(_assignment("asg-1", rid="rev-a"))
    store.assign(_assignment("asg-2", rid="rev-fm"))
    store.add_formalization(_formalization())
    store.add_formalization(_formalization(rid="rev-fm", aid="asg-2"))
    assert store.case_state("sclb-003") == "awaiting_review"


def test_formalization_without_assignment_is_refused():
    store = ReviewStore()
    store.add_reviewer(_reviewer("rev-a"))
    with pytest.raises(ValueError):
        store.add_formalization(_formalization())


def test_formalization_without_blind_attestation_is_refused():
    store = _store_with_two_reviewers()
    with pytest.raises(ValueError):
        store.add_formalization(_formalization(blind_attestation=False))


def test_formalization_predating_its_assignment_is_refused():
    store = ReviewStore()
    store.add_reviewer(_reviewer("rev-a"))
    store.assign(_assignment("asg-1", assigned_at="2026-12-13"))
    with pytest.raises(ValueError):
        store.add_formalization(_formalization(recorded_at="2026-12-12"))


def test_assignment_that_saw_system_output_is_refused():
    store = ReviewStore()
    store.add_reviewer(_reviewer("rev-a"))
    with pytest.raises(ValueError):
        store.assign(_assignment("asg-1", system_output_seen=True))


def test_holdout_assignment_and_formalization_are_refused():
    store = ReviewStore(holdout_ids={"sclb-007"})
    store.add_reviewer(_reviewer("rev-a"))
    with pytest.raises(ValueError):
        store.assign(_assignment("asg-1", case="sclb-007"))
    store.assign(_assignment("asg-2", case="sclb-003"))
    with pytest.raises(ValueError):
        store.add_formalization(
            _formalization(case="sclb-007", aid="asg-2"))


def test_disagreement_needs_an_adjudication_record_to_close():
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    store.add_formalization(_formalization(
        rid="rev-b", aid="asg-2", reading="reading-two",
        formalization="a ∧ c", expected_state="AMBIGUOUS"))
    assert store.case_state("sclb-003") == "reviewed"
    store.add_adjudication(AdjudicationRecord(
        disagreement_id="disagreement-test-1", case_id="sclb-003",
        classification="interpretation dispute",
        description="two readings recorded in the test",
        source="tests/test_ground_truth.py",
        outcome="unresolved", recorded_at="2026-12-13"))
    assert store.case_state("sclb-003") == "adjudicated"


def test_store_round_trip_and_audit_trail():
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    data = store.to_json()
    assert data["protocol_version"] == PROTOCOL_VERSION
    clone = ReviewStore.from_json(data, holdout_ids={"sclb-007"})
    assert clone.case_state("sclb-003") == "awaiting_review"
    actions = [e["action"] for e in data["audit_trail"]]
    assert actions == [
        "reviewer_recorded", "reviewer_recorded",
        "case_assigned", "case_assigned", "formalization_recorded",
    ]


def test_audit_trail_mismatch_is_refused_on_load():
    store = _store_with_two_reviewers()
    data = store.to_json()
    data["audit_trail"] = []
    with pytest.raises(ValueError):
        ReviewStore.from_json(data)


# -- agreement statistics ---------------------------------------------


def test_agreement_statistics_come_from_recorded_formalizations_only():
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    store.add_formalization(_formalization(rid="rev-b", aid="asg-2"))
    stats = store.agreement_statistics()
    assert stats == {
        "cases_with_two_or_more_formalizations": 1,
        "agreements": 1, "rate": 1.0, "measurable": True,
    }
    store2 = _store_with_two_reviewers()
    store2.add_formalization(_formalization())
    store2.add_formalization(_formalization(
        rid="rev-b", aid="asg-2", reading="reading-two"))
    assert store2.agreement_statistics()["agreements"] == 0


# -- taxonomy ----------------------------------------------------------


def test_taxonomy_classes_are_the_seven_named_classes():
    from semantica.taxonomy import DISAGREEMENT_CLASSES
    assert DISAGREEMENT_CLASSES == (
        "grounding error", "translation error",
        "interpretation dispute", "source ambiguity",
        "dependency gap", "reviewer error", "system error",
    )


def test_adjudication_record_validation():
    with pytest.raises(ValueError):
        AdjudicationRecord.from_json({
            "disagreement_id": "d", "case_id": "c",
            "classification": "vibes", "description": "x",
            "source": "y", "outcome": "resolved",
            "resolution": "z", "recorded_at": "2026-12-13",
        })
    with pytest.raises(ValueError):
        AdjudicationRecord.from_json({
            "disagreement_id": "d", "case_id": "c",
            "classification": "system error", "description": "x",
            "source": "y", "outcome": "resolved",
            "resolution": None, "recorded_at": "2026-12-13",
        })


def test_seeded_adjudications_are_real_records_with_live_sources():
    data = json.loads((SCLB / "adjudications.json").read_text())
    records = [AdjudicationRecord.from_json(r) for r in data["records"]]
    assert len(records) == 6
    outcomes = {r.disagreement_id: r.outcome for r in records}
    assert outcomes["disagreement-fv20-ita-s81"] == "unresolved"
    assert outcomes["disagreement-cc-s32014-subsection-5"] == "unresolved"
    for rec in records:
        path = rec.source.split()[0]
        assert (ROOT / path).exists(), f"{rec.disagreement_id}: {path}"


# -- corpus records -----------------------------------------------------


def test_recorded_review_store_is_empty_and_loads():
    from benchmark_sclb.scoring import load_store
    store = load_store()
    assert store.reviewers == {}
    assert store.formalizations == []
    assert store.reviewed_case_ids() == []


def test_holdout_lock_and_freeze_are_intact():
    from benchmark_sclb.corpus import (
        selection_record, verify_freeze, verify_holdout_lock)
    assert verify_holdout_lock() == {
        "entries_checked": 60, "problems": [], "intact": True}
    assert verify_freeze()["intact"] is True
    selection = selection_record()
    assert selection["selection_matches_registration"] is True
    assert selection["split_sizes"] == {
        "control": 2, "dev": 18, "val": 20, "holdout": 60}


def test_completion_queue_states_are_exact():
    from benchmark_sclb.completion_queue import build_queue
    from benchmark_sclb.scoring import load_store
    manifest = json.loads((SCLB / "manifest.json").read_text())
    queue = build_queue(manifest, store=load_store())
    assert queue["topics_total"] == 100
    assert queue["counts_by_state"] == {
        "drafted": 15, "source gathered": 2, "unpopulated": 83}
    by_id = {t["id"]: t for t in queue["topics"]}
    assert by_id["sclb-042"]["state"] == "source gathered"
    assert by_id["sclb-047"]["state"] == "source gathered"
    assert by_id["sclb-001"]["state"] == "drafted"
    for topic in queue["topics"]:
        if topic["split"] == "holdout":
            assert topic["state"] == "unpopulated"
            assert topic["source_gathered"] is None
        assert topic["source_material_needed"]
        assert topic["provenance_requirements"]


def test_completion_queue_file_matches_regeneration():
    from benchmark_sclb.completion_queue import build_queue, render
    from benchmark_sclb.scoring import load_store
    manifest = json.loads((SCLB / "manifest.json").read_text())
    queue = build_queue(manifest, store=load_store())
    committed = (SCLB / "completion_queue.json").read_text()
    assert committed == render(queue)


# -- scoring harness -----------------------------------------------------


def test_scoring_harness_reports_todays_true_denominators():
    from benchmark_sclb.scoring import load_store, score_reviewed_cases
    result = score_reviewed_cases(load_store(), {})
    assert result["reviewed_cases"] == 0
    assert result["scored_cases"] == 0
    for metric in result["metrics"].values():
        assert metric == {"numerator": 0, "denominator": 0,
                          "value": None, "measurable": False}


def test_scoring_harness_computes_metrics_on_reviewed_cases():
    from benchmark_sclb.scoring import score_reviewed_cases
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    store.add_formalization(_formalization(rid="rev-b", aid="asg-2"))
    result = score_reviewed_cases(store, {"sclb-003": "VERIFIED"})
    assert result["scored_cases"] == 1
    assert result["metrics"]["accuracy"] == {
        "numerator": 1, "denominator": 1, "value": 1.0,
        "measurable": True}
    wrong = score_reviewed_cases(store, {"sclb-003": "UNSUPPORTED"})
    assert wrong["metrics"]["accuracy"]["value"] == 0.0
    assert wrong["metrics"]["false_refusal_rate"] == {
        "numerator": 1, "denominator": 1, "value": 1.0,
        "measurable": True}
    unrun = score_reviewed_cases(store, {})
    assert unrun["reviewed_but_unrun_cases"] == 1
    assert unrun["scored_cases"] == 0


def test_scoring_harness_keeps_disputed_cases_out_of_denominators():
    from benchmark_sclb.scoring import score_reviewed_cases
    store = _store_with_two_reviewers()
    store.add_formalization(_formalization())
    store.add_formalization(_formalization(
        rid="rev-b", aid="asg-2", reading="reading-two",
        expected_state="AMBIGUOUS"))
    result = score_reviewed_cases(store, {"sclb-003": "VERIFIED"})
    assert result["reference_disputed_cases"] == 1
    assert result["scored_cases"] == 0


# -- report generator -----------------------------------------------------


def test_ground_truth_report_states_the_true_counts():
    from benchmark_sclb.ground_truth_report import generate
    text = generate()
    assert "Validation split evaluated: 0 of 20" in text
    assert "Holdout split evaluated: 0 of 60" in text
    assert "Reviewed under the protocol: 0" in text
    assert "not measurable today" in text
    assert "No independent review has taken place" in text
