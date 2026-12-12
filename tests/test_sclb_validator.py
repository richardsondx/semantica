"""The SCLB bundle validator: audited imports pass,
holdout ids are refused, tampered bundles fail, and the
missing list names what is actually missing."""
import json
from pathlib import Path

from benchmark_sclb.validate_bundle import (missing_ids,
                                            validate_bundle)

SCLB = Path(__file__).resolve().parents[1] / "benchmark_sclb"


def _load(fid):
    return json.loads((SCLB / "cases" / f"{fid}.json").read_text())


def test_audited_copthorne_bundle_validates():
    assert validate_bundle(_load("sclb-032")) == []


def test_holdout_bundle_is_refused_outright():
    manifest = json.loads((SCLB / "manifest.json").read_text())
    holdout_id = next(c["id"] for c in manifest["cases"]
                      if c["split"] == "holdout")
    problems = validate_bundle({"id": holdout_id,
                                "kind": "refuse",
                                "source": "reasonable"})
    assert problems and "frozen" in problems[0]


def test_wrong_source_hash_fails():
    bundle = _load("sclb-032")
    bundle["source_sha256"] = "0" * 64
    problems = validate_bundle(bundle)
    assert any("source_sha256" in p for p in problems)


def test_missing_list_reflects_the_population_state():
    missing = missing_ids()
    assert "sclb-032" not in missing["dev_no_fixture"]
    assert "sclb-032" not in missing["dev_not_audited"]
    assert "sclb-021" in missing["dev_no_fixture"]
    assert "sclb-003" in missing["dev_not_audited"]
    assert len(missing["val_no_fixture"]) == 20
