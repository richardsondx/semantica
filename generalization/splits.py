#!/usr/bin/env python3
"""Frozen generalization splits for the Prompt 5 study.

This module builds the split manifests the comparative study
runs against. The rules are code, and the output is frozen:
splits_manifest.json carries a freeze hash over its own
contents, and --check rebuilds the manifest from the sources
and fails on any drift.

Partition rule for the benchmark100 provisions: the SHA-256
of "semantica-generalization-v1:<id>", first eight hex
digits, modulo 10. Buckets 0 to 4 are dev, 5 to 6 are
validation, 7 to 9 are holdout. The rule uses the case id
only. It never reads a run result, so no outcome can move a
case between partitions.

The SCLB splits are not rebuilt. The manifest adopts the
frozen benchmark_sclb splits (2 control, 18 dev, 20 val,
60 holdout) unchanged and records the source hash. The
validation and holdout partitions of every corpus stay
frozen and unused for tuning. The arm runners in this
package refuse any case outside the dev partition (the
SCLB control cases are reported separately, as controls).

Categories come from declared data only: the provision
file's own fields, the SCLB manifest's own fields, and a
fixed list of provision ids whose unresolved scope the
climb record names. No category is derived from a run.

Evidence class: every case in these manifests is scored
against declared references (the expectations and faithful
models committed in the corpus files). No case carries an
independently reviewed label. Prompt 4 recorded 0 reviewed
cases, and this study changes none of that.

Usage:
  python generalization/splits.py          rebuild + write
  python generalization/splits.py --check  verify the freeze
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MANIFEST_PATH = HERE / "splits_manifest.json"
STUDY = "semantica-generalization"
VERSION = 1
FROZEN_ON = "2026-12-13"
PARTITION_PREFIX = "semantica-generalization-v1:"

# Provision ids whose local result the climb record flags
# with an unresolved scope guard (benchmark100/CLIMB.md).
# A local result on one of these cannot certify the whole
# provision, so the manifest marks the dependency axis.
UNRESOLVED_SCOPE_IDS = (
    "cc-s320.14", "cc-s334", "cc-s745", "clc-s169", "clc-s174",
    "cpp-s44", "cea-s22", "fda-s31", "ei-s10", "cit-s11",
    "cit-s22", "oas-s12", "ei-s67", "clc-s239", "ita-s38",
    "ei-s36", "oas-s19-6-f", "oas-s11-2", "ei-s8-1", "cit-s22-2",
)

_CROSS_REFERENCE = re.compile(
    r"subject to|notwithstanding|despite|except", re.IGNORECASE)

_AMBIGUITY_BY_SLICE = {
    "deterministic": "none declared",
    "mixed": "mixed content",
    "open_or_delegated": "open or delegated",
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_hash(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def partition_for(case_id: str) -> str:
    """The frozen partition rule. Id only, never a result."""
    digest = hashlib.sha256(
        (PARTITION_PREFIX + case_id).encode()).hexdigest()
    bucket = int(digest[:8], 16) % 10
    if bucket < 5:
        return "dev"
    if bucket < 7:
        return "validation"
    return "holdout"


def provision_categories(entry: dict) -> dict:
    text = entry.get("text_en", "")
    if entry["id"] in UNRESOLVED_SCOPE_IDS:
        dependency = "unresolved dependency"
    elif _CROSS_REFERENCE.search(text):
        dependency = "cross-reference marker"
    else:
        dependency = "none declared"
    return {
        "act_family": entry.get("act", entry["id"].split("-")[0]),
        "structure": entry["slice"],
        "ambiguity_type": _AMBIGUITY_BY_SLICE[entry["slice"]],
        "dependency_complexity": dependency,
        "language": "en+fr" if entry.get("text_fr") else "en",
        "origin": "real",
    }


def build_manifest() -> dict:
    provisions_path = ROOT / "benchmark100" / "provisions100.json"
    data = json.loads(provisions_path.read_text())
    entries = data["provisions"] if isinstance(data, dict) else data
    provision_cases = [
        {"id": e["id"], "partition": partition_for(e["id"]),
         "categories": provision_categories(e)}
        for e in entries
    ]

    sclb_path = ROOT / "benchmark_sclb" / "manifest.json"
    sclb = json.loads(sclb_path.read_text())
    sclb_cases = []
    for c in sclb["cases"]:
        challenge = c.get("challenge", "")
        sclb_cases.append({
            "id": c["id"],
            "partition": c["split"],
            "categories": {
                "act_family": "court case",
                "structure": c.get("expected_regime", ""),
                "ambiguity_type": challenge,
                "dependency_complexity": "none declared",
                "language": "bilingual" if "Bilingual" in challenge
                            else "en",
                "origin": "real",
            },
        })

    adversarial = json.loads(
        (ROOT / "benchmark_adversarial" / "results.json").read_text())
    synthetic = [
        {
            "corpus": "benchmark_adversarial",
            "source": "benchmark_adversarial/results.json",
            "source_sha256": _file_hash(
                ROOT / "benchmark_adversarial" / "results.json"),
            "cases": adversarial["totals"]["cases"],
            "origin": "synthetic",
            "note": "Generated adversarial cases from Prompt 1. "
                    "Development-side by construction. Scored by "
                    "the adversarial gate, not by the arm runners.",
        },
        {
            "corpus": "sclb_simulations",
            "source": "benchmark_sclb/RESULTS.md",
            "source_sha256": _file_hash(
                ROOT / "benchmark_sclb" / "RESULTS.md"),
            "cases": 85,
            "origin": "synthetic",
            "note": "Four-stage simulations on the 85 unpopulated "
                    "SCLB topics. They exercise mechanics on "
                    "hypothetical rules and evaluate no historical "
                    "case.",
        },
        {
            "corpus": "traps",
            "source": "traps/",
            "source_sha256": None,
            "cases": len(list((ROOT / "traps").glob("*.json"))),
            "origin": "synthetic",
            "note": "Hand-built trap cases. Development-side.",
        },
    ]

    transfer_path = ROOT / "transfer100" / "first.json"
    transfer = json.loads(transfer_path.read_text())

    manifest = {
        "study": STUDY,
        "version": VERSION,
        "frozen_on": FROZEN_ON,
        "partition_rule": (
            "sha256('semantica-generalization-v1:' + id), first "
            "eight hex digits, modulo 10: 0-4 dev, 5-6 "
            "validation, 7-9 holdout. SCLB partitions are the "
            "frozen benchmark_sclb splits, adopted unchanged."),
        "evidence_class": (
            "declared references only. No case in this manifest "
            "carries an independently reviewed label."),
        "corpora": {
            "benchmark100": {
                "source": "benchmark100/provisions100.json",
                "source_sha256": _file_hash(provisions_path),
                "cases": provision_cases,
            },
            "sclb": {
                "source": "benchmark_sclb/manifest.json",
                "source_sha256": _file_hash(sclb_path),
                "note": "Splits adopted unchanged from the frozen "
                        "SCLB manifest. val and holdout stay "
                        "sealed; the review store refuses holdout "
                        "assignments and formalizations.",
                "cases": sclb_cases,
            },
            "synthetic": synthetic,
            "transfer100": {
                "source": "transfer100/first.json",
                "source_sha256": _file_hash(transfer_path),
                "cases": len(transfer["rows"]),
                "origin": "real",
                "note": "External Canadian Acts from the frozen "
                        "first transfer run. Development-side "
                        "record; the arm runners do not re-run it.",
            },
        },
    }
    manifest["freeze_hash"] = freeze_hash(manifest)
    return manifest


def freeze_hash(manifest: dict) -> str:
    body = {k: v for k, v in manifest.items() if k != "freeze_hash"}
    canonical = json.dumps(body, sort_keys=True,
                           separators=(",", ":")).encode()
    return _sha256_bytes(canonical)


def dev_provision_ids(manifest: dict) -> list:
    return [c["id"] for c in manifest["corpora"]["benchmark100"]["cases"]
            if c["partition"] == "dev"]


def partition_counts(manifest: dict) -> dict:
    out = {}
    for corpus in ("benchmark100", "sclb"):
        counts = {}
        for c in manifest["corpora"][corpus]["cases"]:
            counts[c["partition"]] = counts.get(c["partition"], 0) + 1
        out[corpus] = counts
    return out


def main() -> int:
    manifest = build_manifest()
    if "--check" in sys.argv:
        if not MANIFEST_PATH.exists():
            print("splits_manifest.json is missing")
            return 1
        recorded = json.loads(MANIFEST_PATH.read_text())
        if recorded.get("freeze_hash") != manifest["freeze_hash"]:
            print("FREEZE DRIFT: the rebuilt manifest differs "
                  "from the frozen one")
            return 1
        print(f"freeze ok: {manifest['freeze_hash'][:16]}... "
              f"counts {partition_counts(manifest)}")
        return 0
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"wrote {MANIFEST_PATH.name}: freeze "
          f"{manifest['freeze_hash'][:16]}... "
          f"counts {partition_counts(manifest)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
