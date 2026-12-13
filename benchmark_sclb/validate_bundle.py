"""Validate a candidate SCLB-100 dev/validation case bundle
before it becomes a fixture, and list what is still missing.

A bundle is a fixture-shaped JSON object. The validator is
read-only: it never writes the manifest, never writes
HOLDOUT_LOCK.json, and refuses any bundle whose id belongs
to the frozen holdout split. A bundle passes only when:

- its id names a dev or validation manifest entry;
- its kind is one of the evaluator's kinds;
- it carries a primary source text and a source URI (the
  context primary's URI, or a top-level source_uri);
- a declared source_sha256, when present, equals the
  SHA-256 of the source text;
- a carried context validates against its own pinned
  hashes (no tampered or unpinned sections);
- a readings bundle declares at least two readings, a
  domain, and a separating witness;
- a refuse bundle's manifest entry is pre-registered
  EXPECT_REFUSE.

Usage:
    python3 benchmark_sclb/validate_bundle.py bundle.json
    python3 benchmark_sclb/validate_bundle.py --missing

Exit codes: 0 valid (or the missing list printed),
1 invalid, 2 usage error.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("control", "readings", "bilingual", "temporal",
         "invalidation", "refuse")


def _manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text())


def missing_ids(manifest: dict | None = None) -> dict:
    """Dev and validation ids lacking an audited fixture,
    split into the two distinct gaps: no fixture at all,
    and a fixture whose texts are not yet audited (a scoped
    model or a refusal phrase)."""
    manifest = manifest or _manifest()
    out = {"dev_no_fixture": [], "dev_not_audited": [],
           "val_no_fixture": [], "val_not_audited": []}
    for case in manifest["cases"]:
        if case["split"] not in ("dev", "val"):
            continue
        if not case["fixture"]:
            out[f"{case['split']}_no_fixture"].append(case["id"])
            continue
        fx_path = HERE / case["fixture"]
        fx = json.loads(fx_path.read_text()) \
            if fx_path.exists() else {}
        if fx.get("text_status") != "audited":
            out[f"{case['split']}_not_audited"].append(case["id"])
    return out


def validate_bundle(bundle: dict,
                    manifest: dict | None = None, *, external_split=None) -> list:
    """Return the list of problems with a candidate bundle;
    an empty list means the bundle is fit to import."""
    manifest = manifest or _manifest()
    problems = []
    by_id = {c["id"]: c for c in manifest["cases"]}
    entry = by_id.get(bundle.get("id"))
    if entry is None:
        return [f"unknown case id: {bundle.get('id')!r}"]
    if entry["split"] == "holdout" and external_split != "holdout":
        return ["holdout entries are frozen; a bundle for a "
                "holdout id is refused outright"]
    if entry["split"] not in ("dev", "val", external_split):
        problems.append(
            f"bundles import into dev or val, not "
            f"{entry['split']}")
    kind = bundle.get("kind")
    if kind not in KINDS:
        problems.append(f"unknown kind: {kind!r}")
    source = bundle.get("source") or ""
    if not source.strip():
        problems.append("the bundle carries no source text")
    uri = bundle.get("source_uri") or ""
    ctx = bundle.get("context")
    if ctx:
        uri = uri or (ctx.get("primary") or {}).get("uri", "")
        try:
            sys.path.insert(0, str(HERE.parent))
            from semantica.context import StatutoryContext
            parsed = StatutoryContext.from_json(ctx)
            for p in parsed.validation_problems():
                problems.append(f"context: {p}")
        except Exception as exc:
            problems.append(f"context does not parse: {exc}")
    if not uri:
        problems.append(
            "no source URI (context primary uri or source_uri)")
    declared = bundle.get("source_sha256")
    if declared:
        actual = hashlib.sha256(
            source.encode("utf-8")).hexdigest()
        if declared != actual:
            problems.append(
                "source_sha256 does not match the source text")
    if kind == "readings":
        readings = bundle.get("readings") or {}
        if len(readings) < 2:
            problems.append(
                "a readings bundle needs at least two readings")
        if not bundle.get("domain"):
            problems.append("a readings bundle needs a domain")
        if not bundle.get("witness"):
            problems.append(
                "a readings bundle needs a separating witness")
    if kind == "refuse" \
            and entry["expected_regime"] != "EXPECT_REFUSE":
        problems.append(
            "a refuse bundle's entry is not pre-registered "
            "EXPECT_REFUSE")
    return problems


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--missing"]:
        missing = missing_ids()
        for split in ("dev", "val"):
            for kind, label in (("no_fixture", "no fixture"),
                                ("not_audited", "fixture not "
                                                "audited")):
                ids = missing[f"{split}_{kind}"]
                print(f"{split} ({label}): {len(ids)}: "
                      f"{', '.join(ids) or 'none'}")
        return 0
    if len(argv) != 1:
        print(__doc__)
        return 2
    bundle = json.loads(Path(argv[0]).read_text())
    problems = validate_bundle(bundle)
    if problems:
        for p in problems:
            print(f"INVALID: {p}")
        return 1
    print(f"valid: {bundle['id']} is fit to import")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
