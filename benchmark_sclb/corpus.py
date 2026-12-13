"""Selection, freeze and access records for the SCLB splits.

The split selection is pre-registered in manifest.json: 2
control, 18 dev, 20 validation, 60 holdout. The holdout is
sealed from development in three places, and this module
checks all three records agree:

- HOLDOUT_LOCK.json pins the hash of each holdout manifest
  entry. `verify_holdout_lock` recomputes every pin.
- freeze_record.json records the manifest hash and the lock
  hash at freeze time. `verify_freeze` recomputes both.
- access_log.json is the append-only log of recorded access
  to validation and holdout material. Development runs of
  the scoring harness and the report generator read the log.
  They never write it. Access is recorded as its own act,
  by the person or run that takes it.

The development validator refuses holdout bundles outright
(validate_bundle.py) and the review store refuses holdout
assignments and formalizations (semantica/review.py). The
only route to a holdout result is an external pack through
blind.py, checked against its precommitted digest.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

SPLIT_SIZES = {"control": 2, "dev": 18, "val": 20, "holdout": 60}


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text())


def selection_record(manifest: dict | None = None) -> dict:
    """The recorded selection: split sizes from the manifest.

    The selection was pre-registered with the manifest. This
    function states it from the manifest itself, so a changed
    manifest changes the record and the drift is visible.
    """
    manifest = manifest or load_manifest()
    counts = {}
    for case in manifest["cases"]:
        counts[case["split"]] = counts.get(case["split"], 0) + 1
    return {
        "corpus": manifest["benchmark"],
        "version": manifest["version"],
        "selection_source": "benchmark_sclb/manifest.json",
        "split_sizes": counts,
        "expected_split_sizes": SPLIT_SIZES,
        "selection_matches_registration": counts == SPLIT_SIZES,
    }


def verify_holdout_lock(manifest: dict | None = None) -> dict:
    """Recompute every holdout pin in HOLDOUT_LOCK.json."""
    manifest = manifest or load_manifest()
    lock = json.loads((HERE / "HOLDOUT_LOCK.json").read_text())["entries"]
    holdout = {c["id"]: c for c in manifest["cases"] if c["split"] == "holdout"}
    problems = []
    if set(lock) != set(holdout):
        problems.append("lock entries and holdout ids differ")
    for case_id, entry in holdout.items():
        canonical = json.dumps(
            entry, sort_keys=True, ensure_ascii=False).encode()
        if lock.get(case_id) != _sha256(canonical):
            problems.append(f"holdout pin mismatch: {case_id}")
    return {"entries_checked": len(holdout), "problems": problems,
            "intact": not problems}


def verify_freeze() -> dict:
    """Check freeze_record.json against the files it froze."""
    record = json.loads((HERE / "freeze_record.json").read_text())
    manifest_hash = _sha256((HERE / "manifest.json").read_bytes())
    lock_hash = _sha256((HERE / "HOLDOUT_LOCK.json").read_bytes())
    problems = []
    if record["manifest_sha256"] != manifest_hash:
        problems.append("manifest changed since the freeze")
    if record["holdout_lock_sha256"] != lock_hash:
        problems.append("holdout lock changed since the freeze")
    return {"frozen_at": record["frozen_at"], "problems": problems,
            "intact": not problems}


def load_access_log() -> list:
    return json.loads((HERE / "access_log.json").read_text())["entries"]


def record_access(actor: str, action: str, target: str, at: str,
                  note: str = "") -> dict:
    """Append one access entry and return it.

    This is the only function in the corpus machinery that
    writes the log, and it is called by the act of access,
    never by a report or a scoring run.
    """
    path = HERE / "access_log.json"
    data = json.loads(path.read_text())
    entry = {
        "seq": len(data["entries"]) + 1,
        "actor": actor, "action": action, "target": target,
        "at": at, "note": note,
    }
    data["entries"].append(entry)
    path.write_text(json.dumps(data, indent=1) + "\n")
    return entry
