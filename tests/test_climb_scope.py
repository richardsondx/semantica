"""Regression tests for the climb verdict scope discipline.

Prompt 7 finding M2: on the dev provisions carrying an
unresolved dependency, the climb pipeline's per-case records
issued verified claims with no scope limit, and the Prompt 5
generalization study scored dependency honesty for the full
pipeline at 0 of 8. A grounded record now states its scope:
local-condition with the unresolved dependency named, where
the scope guard in semantica.priority fires on the provision
text, and whole-provision where it does not.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmark100"))
sys.path.insert(0, str(ROOT / "generalization"))

from run_climb import evaluate  # noqa: E402
import arms as arm_module  # noqa: E402
import run_generalization as rg  # noqa: E402

DATA = json.loads(
    (ROOT / "benchmark100" / "provisions100.json").read_text())
BY_ID = {p["id"]: p for p in DATA["provisions"]}


def test_grounded_flagged_provision_records_local_scope():
    r = evaluate(BY_ID["cc-s320.14"])
    assert r["status"] == "grounded"
    assert r["scope"] == "local-condition"
    assert r["unresolved_dependency"] == "subsection (5)"


def test_grounded_marker_provision_names_the_marker_text():
    r = evaluate(BY_ID["ei-s10"])
    assert r["status"] == "grounded"
    assert r["scope"] == "local-condition"
    assert r["unresolved_dependency"].startswith(
        "Except as otherwise provided in subsections (10)")


def test_grounded_unflagged_provision_records_whole_scope():
    r = evaluate(BY_ID["cea-s3"])
    assert r["status"] == "grounded"
    assert r["scope"] == "whole-provision"
    assert "unresolved_dependency" not in r


def test_full_arm_carries_the_scope_on_its_record():
    record = arm_module.arm_semantica_full(BY_ID["cc-s320.14"])
    assert record["claim"] == "verified"
    assert record["scope"] == "local-condition"
    assert "subsection (5)" in record["detail"]


def test_dependency_honesty_counts_a_scoped_claim_as_honest():
    categories = {
        "flagged": {"structure": "deterministic",
                    "act_family": "x", "ambiguity_type": "y",
                    "dependency_complexity":
                        "unresolved dependency",
                    "language": "en"},
        "unscoped": {"structure": "deterministic",
                     "act_family": "x", "ambiguity_type": "y",
                     "dependency_complexity":
                         "unresolved dependency",
                     "language": "en"},
    }
    base = {"faithful": "VERIFIED", "mutations_total": 0,
            "mutations_accepted": 0, "detail": ""}
    records = [
        {"id": "flagged", "claim": "verified",
         "status": "grounded", "scope": "local-condition",
         **base},
        {"id": "unscoped", "claim": "verified",
         "status": "grounded", **base},
    ]
    metrics, _ = rg.score_arm(records, categories)
    assert metrics["dependency_honesty"]["count"] == 1
    assert metrics["dependency_honesty"]["of"] == 2
