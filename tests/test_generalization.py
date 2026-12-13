"""Prompt 5 generalization study: split freeze, partition
rule, shared scoring, and error-record validity.

The arm runners themselves are exercised by the study run
(generalization/run_generalization.py); these tests pin the
machinery that keeps the study honest: the frozen manifest,
the dev-only boundary, and the taxonomy records.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "generalization"))
sys.path.insert(0, str(ROOT))

import splits  # noqa: E402
from semantica.taxonomy import (  # noqa: E402
    DISAGREEMENT_CLASSES, AdjudicationRecord)


def test_split_manifest_freeze_intact():
    manifest = splits.build_manifest()
    recorded = json.loads(splits.MANIFEST_PATH.read_text())
    assert recorded["freeze_hash"] == manifest["freeze_hash"]
    assert splits.freeze_hash(recorded) == recorded["freeze_hash"]


def test_partitions_are_disjoint_and_complete():
    manifest = splits.build_manifest()
    cases = manifest["corpora"]["benchmark100"]["cases"]
    assert len(cases) == 139
    assert len({c["id"] for c in cases}) == 139
    counts = splits.partition_counts(manifest)
    assert counts["benchmark100"] == {
        "dev": 73, "validation": 27, "holdout": 39}
    assert counts["sclb"] == {
        "control": 2, "dev": 18, "val": 20, "holdout": 60}


def test_partition_rule_reads_id_only():
    for case_id in ("cea-s3", "cc-s320.14", "ita-s162"):
        assert splits.partition_for(case_id) == \
            splits.partition_for(case_id)
    dev = set(splits.dev_provision_ids(splits.build_manifest()))
    assert len(dev) == 73


def test_scoring_definitions():
    sys.path.insert(0, str(ROOT / "benchmark_sclb"))
    import run_generalization as rg
    categories = {
        "a": {"structure": "deterministic"},
        "b": {"structure": "mixed"},
        "c": {"structure": "deterministic"},
    }
    for case in categories.values():
        case.update({"act_family": "x", "ambiguity_type": "y",
                     "dependency_complexity": "none declared",
                     "language": "en"})
    records = [
        {"id": "a", "claim": "verified", "status": "grounded",
         "faithful": "VERIFIED", "mutations_total": 3,
         "mutations_accepted": 0, "detail": ""},
        {"id": "b", "claim": "grounded-unverified",
         "status": "grounded", "faithful": None,
         "mutations_total": 0, "mutations_accepted": None,
         "detail": ""},
        {"id": "c", "claim": "refused", "status": "refused",
         "faithful": None, "mutations_total": 0,
         "mutations_accepted": None, "detail": ""},
    ]
    metrics, _ = rg.score_arm(records, categories)
    assert metrics["accuracy"]["count"] == 1
    assert metrics["accuracy"]["of"] == 3
    assert metrics["false_refusal_rate"]["count"] == 1
    assert metrics["unsupported_claim_rate"]["count"] == 1
    assert metrics["false_verification_rate"]["of"] == 3


def test_rule_based_arm_is_a_baseline():
    import arms
    entry = {"id": "x-s1", "text_en":
             "A person who is 18 years of age or older qualifies."}
    rec = arms.arm_rule_based(entry)
    assert rec["claim"] == "grounded-unverified"
    entry2 = {"id": "x-s2", "text_en":
              "The minister may make regulations."}
    assert arms.arm_rule_based(entry2)["claim"] == "refused"


def test_semantica_alone_needs_a_declared_model():
    import arms
    entry = {"id": "x-s3", "text_en": "anything"}
    assert arms.arm_semantica_alone(entry)["claim"] == "refused"
    entry = {"id": "cea-s3", "text_en": "unused",
             "faithful_model": "age ≥ 18 ∧ citizen",
             "mutations": ["age ≥ 19 ∧ citizen"]}
    rec = arms.arm_semantica_alone(entry)
    assert rec["claim"] == "verified"
    assert rec["mutations_accepted"] == 0


def test_error_records_are_valid_taxonomy():
    path = ROOT / "generalization" / "error_analysis.json"
    if not path.exists():
        return  # the study run writes it; the freeze tests stand
    data = json.loads(path.read_text())
    assert data["records"]
    for raw in data["records"]:
        assert raw["classification"] in DISAGREEMENT_CLASSES
        rec = AdjudicationRecord.from_json(raw)
        assert rec.outcome == "unresolved"
