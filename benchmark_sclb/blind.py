"""Evaluate a complete independently pinned external split without editing its lock."""
import argparse
import hashlib
import json
from pathlib import Path

from .run_sclb import HERE, evaluate_fixture
from .validate_bundle import validate_bundle


def digest(data):
    return hashlib.sha256(data).hexdigest()


def evaluate(pack, pin, split):
    if digest(pack) != pin:
        raise ValueError("external bundle digest differs from precommitment")
    data = json.loads(pack)
    raw = (HERE / "manifest.json").read_bytes()
    if data["manifest_sha256"] != digest(raw):
        raise ValueError("manifest mismatch")
    manifest = json.loads(raw)
    expected = {c["id"]: c for c in manifest["cases"] if c["split"] == split}
    if len(expected) != {"val": 20, "holdout": 60}[split]:
        raise ValueError("unexpected split size")
    fixtures = data["cases"]
    if len(fixtures) != len(expected) or {f["id"] for f in fixtures} != set(expected):
        raise ValueError("split missing, duplicated or contaminated")
    lock = json.loads((HERE / "HOLDOUT_LOCK.json").read_bytes())["entries"]
    for fx in fixtures:
        entry = expected[fx["id"]]
        if split == "holdout":
            canonical = json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()
            if digest(canonical) != lock[entry["id"]]:
                raise ValueError("holdout metadata changed")
        # Validation only. Never import a fixture or rewrite the manifest.
        errors = validate_bundle(fx, manifest, external_split=split)
        reviewers = {r.strip() for r in fx.get("reviewers", []) if r.strip()}
        if (errors or len(reviewers) < 2 or fx.get("text_status") != "audited"
                or not fx.get("source_sha256") or not fx.get("as_of")
                or not fx.get("rationale") or fx["kind"] == "control"
                or ((fx["kind"] == "refuse") != (entry["expected_regime"] == "EXPECT_REFUSE"))):
            raise ValueError(f"incomplete independent audit {entry['id']} {errors}")
        if fx["kind"] == "readings" and not (fx.get("graph") or
                                               (fx.get("context") and fx.get("canons"))):
            raise ValueError("no resolution stage")
    return {f["id"]: evaluate_fixture(f) for f in fixtures}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["val", "holdout"])
    parser.add_argument("pack", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    rows = evaluate(args.pack.read_bytes(), args.sha256, args.split)
    print(json.dumps(dict(split=args.split, sha256=args.sha256, results=rows), indent=2))
    raise SystemExit(int(any(v is False for row in rows.values() for v in row.values())))
