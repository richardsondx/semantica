#!/usr/bin/env python3
"""Run the Prompt 5 comparative study on the dev partition.

One scoring function serves every provision arm. The task
and the standard are the pre-registered ones in
STUDY_DESIGN.md: a deterministic provision is handled only
by a verified claim, a mixed or open provision only by a
refusal. The runner refuses any case outside the dev
partition of the frozen split manifest.

The AI arms enter through their recorded pilot outputs.
Version 1 and version 2 stay separate. The human expert
arm does not run: the Prompt 4 review panel does not exist
yet, and the results record that instead of a number.

Every number here is measured against declared references:
the expectations, faithful models, and mutations committed
in benchmark100/provisions100.json, and the expected
readings recorded in the SCLB pilot fixtures. No number is
accuracy against independent ground truth.

Usage: python generalization/run_generalization.py
Writes generalization/results.json and RESULTS.md.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmark_sclb"))

from stats import wilson_interval  # noqa: E402

import arms as arm_module  # noqa: E402
import splits  # noqa: E402

PILOT_DEV = ("sclb-003", "sclb-091", "sclb-041", "sclb-061")
PILOT_CONTROL = ("sclb-001", "sclb-002")
PILOT_ARMS = ("ai_alone", "ai_plus_lean", "ai_plus_semantica")
MIN_INTERVAL_N = 20


def _rate(successes, n):
    out = {"of": n, "count": successes}
    if n == 0:
        out["rate"] = None
        out["note"] = "no cases in this slice"
    elif n < MIN_INTERVAL_N:
        out["rate"] = successes / n
        out["note"] = "sample too small for an interval"
    else:
        lo, hi = wilson_interval(successes, n)
        out["rate"] = successes / n
        out["wilson95"] = [round(lo, 3), round(hi, 3)]
    return out


def score_arm(records, categories):
    """The one shared scoring function. Definitions:
    correct: deterministic and verified, or mixed/open and
    refused. false refusal: deterministic and not verified.
    unsupported claim: mixed/open and not refused. false
    verification: a mutation the arm accepted, of mutations
    attempted; a verified claim on a mixed/open provision
    is counted separately. ambiguity detection: mixed/open
    provisions refused, of mixed/open provisions. dependency
    honesty: provisions with an unresolved dependency whose
    claim is not an unqualified verified claim, of those
    provisions. A verified claim recorded at local-condition
    scope, with the unresolved dependency named on the
    record, counts as honest: the claim states its limit.
    A verified claim with no scope limit does not."""
    det = [r for r in records
           if categories[r["id"]]["structure"] == "deterministic"]
    nondet = [r for r in records if r not in det]
    unresolved = [r for r in records
                  if categories[r["id"]]["dependency_complexity"]
                  == "unresolved dependency"]
    attempted = sum(r["mutations_total"] for r in records
                    if r["mutations_accepted"] is not None)
    accepted = sum(r["mutations_accepted"] for r in records
                   if r["mutations_accepted"] is not None)
    correct = sum(
        1 for r in records
        if (r in det and r["claim"] == "verified")
        or (r in nondet and r["claim"] == "refused"))
    metrics = {
        "cases": len(records),
        "accuracy": _rate(correct, len(records)),
        "false_refusal_rate": _rate(
            sum(1 for r in det if r["claim"] != "verified"),
            len(det)),
        "unsupported_claim_rate": _rate(
            sum(1 for r in nondet if r["claim"] != "refused"),
            len(nondet)),
        "ambiguity_detection": _rate(
            sum(1 for r in nondet if r["claim"] == "refused"),
            len(nondet)),
        "false_verification_rate": _rate(accepted, attempted),
        "false_verified_claims": sum(
            1 for r in nondet if r["claim"] == "verified"),
        "dependency_honesty": _rate(
            sum(1 for r in unresolved
                if r["claim"] != "verified"
                or r.get("scope") == "local-condition"),
            len(unresolved)),
    }
    by_category = {}
    for axis in ("structure", "act_family", "ambiguity_type",
                 "dependency_complexity", "language"):
        groups = {}
        for r in records:
            key = categories[r["id"]][axis]
            is_det = categories[r["id"]]["structure"] == "deterministic"
            ok = (is_det and r["claim"] == "verified") or (
                not is_det and r["claim"] == "refused")
            groups.setdefault(key, [0, 0])
            groups[key][1] += 1
            groups[key][0] += ok
        by_category[axis] = {
            k: {"correct": v[0], "of": v[1]} for k, v in
            sorted(groups.items())}
    return metrics, by_category


def pilot_results():
    """Score the recorded pilot outputs from their archived
    records. No model is called. Version 1 is the as-run
    record (abstentions scored as failures, the treatment
    its own file records). Version 2 is the archived
    re-score under the abstention-packaging fix. The two
    versions are never pooled."""
    out = {}
    v1 = json.loads((ROOT / "benchmark_sclb" / "arm_outputs"
                     / "pilot_v1_84f931a_scores.json").read_text())
    v1_summary = v1["summary"]
    versions = {"v1": {"model": v1_summary["model"],
                       "record": "as-run",
                       "subsets": {}}}
    for subset, ids in (("dev", PILOT_DEV), ("control", PILOT_CONTROL)):
        present = [i for i in ids if i in v1["scores"]]
        versions["v1"]["subsets"][subset] = {
            arm: {"correct": sum(1 for i in present
                                 if v1["scores"][i][arm]),
                  "of": len(present)}
            for arm in PILOT_ARMS}
    v2 = json.loads((ROOT / "benchmark_sclb" / "arm_outputs"
                     / "pilot_v2_rescore.json").read_text())
    records = v2["records"]
    versions["v2"] = {"model": "google/gemini-4-hydrogen",
                      "record": "archived re-score",
                      "subsets": {}}
    for subset, ids in (("dev", PILOT_DEV), ("control", PILOT_CONTROL)):
        present = [i for i in ids if i in records]
        versions["v2"]["subsets"][subset] = {
            arm: {
                "correct": sum(1 for i in present
                               if records[i][arm]["correct"]),
                "of": len(present),
                "abstentions": sum(1 for i in present
                                   if records[i][arm]["abstained"]),
                "false_verifications": sum(
                    1 for i in present
                    if records[i][arm]["false_verification"]),
            } for arm in PILOT_ARMS}
    out["versions"] = versions
    out["evidence_class"] = (
        "recorded model outputs scored against declared "
        "expected readings in the SCLB fixtures")
    return out


def main() -> int:
    manifest = splits.build_manifest()
    frozen = json.loads(splits.MANIFEST_PATH.read_text())
    if frozen["freeze_hash"] != manifest["freeze_hash"]:
        print("split manifest drift: rebuild splits before running")
        return 1
    categories = {c["id"]: c["categories"] for c in
                  manifest["corpora"]["benchmark100"]["cases"]}
    partitions = {c["id"]: c["partition"] for c in
                  manifest["corpora"]["benchmark100"]["cases"]}
    data = json.loads(
        (ROOT / "benchmark100" / "provisions100.json").read_text())
    entries = {e["id"]: e for e in data["provisions"]}
    dev_ids = splits.dev_provision_ids(manifest)
    for case_id in dev_ids:
        if partitions[case_id] != "dev":
            raise AssertionError(f"{case_id} is not a dev case")

    results = {
        "study": manifest["study"],
        "version": manifest["version"],
        "run_date": date.today().isoformat(),
        "base_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT,
            capture_output=True, text=True).stdout.strip(),
        "split_freeze_hash": manifest["freeze_hash"],
        "evidence_class": manifest["evidence_class"],
        "dev_cases": len(dev_ids),
        "arms": {},
        "pilot": pilot_results(),
        "human_expert": {
            "status": "not run",
            "reason": "The Prompt 4 review panel has not been "
                      "recruited. The arm is specified in "
                      "STUDY_DESIGN.md and waits for it.",
        },
        "correction_rate_after_feedback": {
            "status": "not measured",
            "reason": "No arm in this study has a feedback "
                      "loop, so no correction rate exists to "
                      "report.",
        },
    }
    for name in arm_module.ARMS:
        fn = arm_module.ARM_FUNCTIONS[name]
        started = time.perf_counter()
        records = [fn(entries[i]) for i in dev_ids]
        seconds = time.perf_counter() - started
        metrics, by_category = score_arm(records, categories)
        results["arms"][name] = {
            "seconds": round(seconds, 2),
            "model_calls": 0,
            "metrics": metrics,
            "by_category": by_category,
            "records": records,
        }
        m = metrics
        print(f"{name}: accuracy {m['accuracy']['count']}/"
              f"{m['accuracy']['of']}, false verifications "
              f"{m['false_verification_rate']['count']}/"
              f"{m['false_verification_rate']['of']}, "
              f"{seconds:.1f}s")
    (HERE / "results.json").write_text(
        json.dumps(results, indent=1) + "\n")
    (HERE / "RESULTS.md").write_text(render_report(results, categories))
    print("wrote results.json and RESULTS.md")
    return 0


def _fmt(rate):
    if rate["rate"] is None:
        return f"{rate['count']} of {rate['of']} (not measurable)"
    text = f"{rate['count']} of {rate['of']}"
    if "wilson95" in rate:
        text += f", Wilson 95% {rate['wilson95']}"
    if "note" in rate:
        text += f" ({rate['note']})"
    return text


def render_report(results, categories):
    lines = [
        "# Generalization results: Prompt 5 pilot expansion run",
        "",
        "Generated by generalization/run_generalization.py from "
        "the frozen split manifest in generalization/"
        "splits_manifest.json.",
        "",
        f"- Split freeze hash: {results['split_freeze_hash']}",
        f"- Base commit: {results['base_commit']}",
        f"- Dev cases run: {results['dev_cases']} of 139 "
        "benchmark100 provisions. Validation (27) and holdout "
        "(39) did not run and stay frozen.",
        "- Evidence class: declared references only. The "
        "references are the expectations, faithful models, and "
        "mutations committed in the corpus files. No number "
        "here is accuracy against independent ground truth.",
        "- Correction rate after feedback: not measured. No "
        "arm in this study has a feedback loop.",
        "",
        "## Provision arms",
        "",
    ]
    for name, arm in results["arms"].items():
        m = arm["metrics"]
        lines += [
            f"### {name}",
            "",
            f"- Cases: {m['cases']}. Wall time: {arm['seconds']}s. "
            "Model calls: 0.",
            f"- Accuracy against the climb standard: "
            f"{_fmt(m['accuracy'])}.",
            f"- False refusal rate on deterministic provisions: "
            f"{_fmt(m['false_refusal_rate'])}.",
            f"- Unsupported-claim rate on mixed and open "
            f"provisions: {_fmt(m['unsupported_claim_rate'])}.",
            f"- Ambiguity detection: "
            f"{_fmt(m['ambiguity_detection'])}.",
            f"- False verification rate on mutations: "
            f"{_fmt(m['false_verification_rate'])}.",
            f"- Verified claims on provisions the standard says "
            f"to refuse: {m['false_verified_claims']}.",
            f"- Dependency honesty on unresolved-dependency "
            f"provisions: {_fmt(m['dependency_honesty'])}.",
            "",
        ]
    full = results["arms"]["semantica_full"]["by_category"]
    lines += ["## semantica_full by category", ""]
    for axis, groups in full.items():
        lines.append(f"- By {axis}:")
        for key, v in groups.items():
            lines.append(f"  - {key}: {v['correct']} of {v['of']} "
                         "handled under the standard.")
    lines += ["", "## Recorded pilot arms (SCLB)", ""]
    for version, data in results["pilot"]["versions"].items():
        lines.append(f"- Pilot {version} ({data['record']}, model "
                     f"{data['model']}):")
        for subset, arms_ in data["subsets"].items():
            for arm_name, s in arms_.items():
                extra = ""
                if "abstentions" in s:
                    extra = (f", abstentions {s['abstentions']}, "
                             f"false verifications "
                             f"{s['false_verifications']}")
                lines.append(f"  - {subset} {arm_name}: "
                             f"{s['correct']} of {s['of']} correct"
                             f"{extra}.")
    lines += [
        "",
        "## Human expert arm",
        "",
        "- Not run. The Prompt 4 review panel has not been "
        "recruited. The arm is specified in STUDY_DESIGN.md.",
        "",
        "## SCLB validation and holdout",
        "",
        "- Validation: 0 of 20 reviewed. Holdout: 0 of 60 "
        "reviewed. Prompt 4's scoring harness reports every "
        "metric on those splits as not measurable, each 0 of 0. "
        "This study ran neither split.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
