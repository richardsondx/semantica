"""The guarantee register must stay machine-checkable.

docs/guarantees.json is the register behind docs/GUARANTEES.md.
A register that drifts from its own schema, invents a status, or
claims PROVED without a theorem would break the discipline the
register exists to enforce, so the suite checks it directly.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = json.loads((ROOT / "docs" / "guarantees.json").read_text(encoding="utf-8"))

REQUIRED_FIELDS = {
    "guarantee_id", "exact_claim", "scope", "trust_assumptions",
    "supporting_evidence", "formal_theorems", "independent_tests",
    "known_counterexamples", "unresolved_dependencies",
    "verification_status", "last_verified_commit",
}
ALLOWED_STATUSES = {
    "PROVED", "INDEPENDENTLY_TESTED", "PARTIALLY_ESTABLISHED",
    "ASSUMED", "REFUTED", "UNESTABLISHED",
}


def _entries():
    entries = REGISTER.get("entries")
    assert isinstance(entries, list) and entries, "register has no entries"
    return entries


def test_register_entries_carry_every_required_field():
    for entry in _entries():
        missing = REQUIRED_FIELDS - set(entry)
        assert not missing, f"{entry.get('guarantee_id')} missing {missing}"


def test_register_statuses_stay_inside_the_allowed_set():
    declared = set(REGISTER.get("statuses", []))
    assert declared == ALLOWED_STATUSES, declared
    for entry in _entries():
        assert entry["verification_status"] in ALLOWED_STATUSES, entry["guarantee_id"]


def test_register_covers_g1_through_g5():
    covered = {entry["guarantee_id"].split(".")[0] for entry in _entries()}
    assert {"G1", "G2", "G3", "G4", "G5"} <= covered, covered


def test_register_ids_are_unique():
    ids = [entry["guarantee_id"] for entry in _entries()]
    assert len(ids) == len(set(ids)), ids


def test_last_verified_commit_is_a_real_commit():
    for entry in _entries():
        commit = entry["last_verified_commit"]
        out = subprocess.run(
            ["git", "cat-file", "-e", f"{commit}^{{commit}}"],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        assert out.returncode == 0, (
            f"{entry['guarantee_id']} names unknown commit {commit}")


def test_no_proved_entry_without_a_formal_theorem():
    for entry in _entries():
        if entry["verification_status"] == "PROVED":
            assert entry["formal_theorems"], (
                f"{entry['guarantee_id']} claims PROVED with no theorem listed")
