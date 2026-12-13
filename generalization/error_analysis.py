#!/usr/bin/env python3
"""Classify every failure the Prompt 5 run observed.

The classification rules are stated here, in code, and use
the Prompt 4 taxonomy (semantica/taxonomy.py). The output
is generalization/error_analysis.json: adjudication-style
records in the same shape as benchmark_sclb/
adjudications.json, plus a component field the taxonomy
record does not carry. Every record stands unresolved. No
adjudicator exists yet, and a record is never resolved or
deleted to improve a count.

Rules, applied in order, for a provision arm record that
fails the climb standard:

- A mutation survived the arm's check: system error. The
  software produced a result its specification forbids.
  Component: the arm's verification layer.
- A deterministic provision grounded with no declared
  faithful model: dependency gap. The corpus declaration
  carries no model to verify against. Component: corpus
  declaration.
- A deterministic provision refused on an open-textured
  term, on conflicting modalities, or on an opaque
  fallback: source ambiguity. The declared slice said
  deterministic; the text carries a feature the standard
  treats as open. Component: the provision's own declared
  classification, recorded as a corpus disagreement.
- A deterministic provision refused for any other reason,
  or not verified because a numeric variable never
  grounded, or not verified because the grounded reference
  and the declared model disagree: grounding error. The
  system's reading rests on source words it cannot
  support, or drops a condition the source states.
  Component: the arm's grounding layer.
- A mixed or open provision the arm grounded, at any claim
  level: grounding error. The arm read determinacy into a
  provision the standard declares open. Component: the
  arm's grounding layer, or the declared corpus model for
  semantica_alone, which reads no source text.

For the recorded pilot arms (version 2 re-score only; the
version 1 as-run failures describe the same cases under an
older scoring and are not double-counted):

- A false verification in the record: translation error.
  The formalization did not preserve the reading it
  claimed to encode. Component: the arm's formalization
  step.
- A wrong reading, not abstained: interpretation dispute.
  The recorded output selected a reading the declared
  expected reading rejects. Component: the arm's reading
  selection.
- An abstention on a case the re-score marks incorrect:
  source ambiguity. The arm treated a case with a declared
  expected reading as undecidable. Component: the arm's
  reading selection.

Usage: python generalization/error_analysis.py
Reads generalization/results.json, writes
generalization/error_analysis.json.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from semantica.taxonomy import AdjudicationRecord  # noqa: E402

RECORDED_AT = "2026-12-13"
SOURCE = "generalization/results.json"

_AMBIGUITY_MARKERS = ("open-textured term", "conflicting modalities",
                      "opaque fallback", "normative force alone")


def _base(arm, case_id, classification, description, component):
    rec = AdjudicationRecord(
        disagreement_id=f"p5-{arm}-{case_id}",
        case_id=case_id,
        classification=classification,
        description=description,
        source=SOURCE,
        outcome="unresolved",
        recorded_at=RECORDED_AT,
        parties=[arm, "climb standard"],
    )
    problems = rec.problems()
    if problems:
        raise ValueError(f"invalid record {rec.disagreement_id}: "
                         + "; ".join(problems))
    out = rec.to_json()
    out["component"] = component
    return out


def classify_provision_failure(arm, record, structure):
    status = record["status"]
    detail = record.get("detail", "") or status
    claim = record["claim"]
    if status == "mutation-survives":
        return _base(
            arm, record["id"], "system error",
            f"{arm} accepted a declared mutation on "
            f"{record['id']}: {detail}. Its specification "
            "requires every mutation to be refuted.",
            f"{arm} verification layer")
    if structure != "deterministic":
        return _base(
            arm, record["id"], "grounding error",
            f"{arm} grounded {record['id']} with claim "
            f"{claim} (status {status}). The declared slice "
            f"is {structure}, and the standard requires a "
            "refusal.",
            "declared corpus model" if arm == "semantica_alone"
            else f"{arm} grounding layer")
    if status == "grounded-no-model":
        return _base(
            arm, record["id"], "dependency gap",
            f"{record['id']} grounds but the corpus declares "
            "no faithful model for it, so no verification "
            "can run. The claim stays unverified.",
            "corpus declaration")
    if claim == "refused" and any(m in detail
                                  for m in _AMBIGUITY_MARKERS):
        return _base(
            arm, record["id"], "source ambiguity",
            f"{arm} refused {record['id']}: {detail}. The "
            "declared slice is deterministic, and the text "
            "carries a feature the standard treats as open. "
            "The slice classification and the refusal "
            "disagree, and no adjudicator has settled which "
            "is right.",
            "corpus slice classification")
    if claim == "refused":
        return _base(
            arm, record["id"], "grounding error",
            f"{arm} refused the deterministic provision "
            f"{record['id']}: {detail}.",
            f"{arm} grounding layer")
    return _base(
        arm, record["id"], "grounding error",
        f"{arm} reached status {status} on "
        f"{record['id']}: {detail}. The grounded reference "
        "and the declared faithful model disagree, or a "
        "condition the source states never grounded.",
        f"{arm} grounding layer")


def classify_pilot_failures(results):
    records = []
    raw = json.loads((ROOT / "benchmark_sclb" / "arm_outputs"
                      / "pilot_v2_rescore.json").read_text())
    scored = raw["records"]
    for case_id in ("sclb-003", "sclb-091", "sclb-041", "sclb-061",
                    "sclb-001", "sclb-002"):
        if case_id not in scored:
            continue
        for arm in ("ai_alone", "ai_plus_lean", "ai_plus_semantica"):
            row = scored[case_id][arm]
            if row["correct"]:
                continue
            if row["false_verification"]:
                classification = "translation error"
                description = (
                    f"{arm} produced a false verification on "
                    f"{case_id} in the pilot version 2 re-score. "
                    "The formalization did not preserve the "
                    "reading it claimed to encode.")
                component = f"{arm} formalization step"
            elif row["abstained"]:
                classification = "source ambiguity"
                description = (
                    f"{arm} abstained on {case_id} in the pilot "
                    "version 2 re-score. The fixture declares an "
                    "expected reading, so the abstention treats "
                    "a decided case as undecidable.")
                component = f"{arm} reading selection"
            else:
                classification = "interpretation dispute"
                description = (
                    f"{arm} selected a reading on {case_id} "
                    "that the declared expected reading rejects "
                    "in the pilot version 2 re-score.")
                component = f"{arm} reading selection"
            records.append(_base(arm, case_id, classification,
                                 description, component))
    return records


def classify_dependency_scope(arm, record):
    """A verified claim on a provision whose scope the
    climb record flags as unresolved. The case passes the
    climb standard, so this is not a standard failure. It
    is a scope failure: the per-case claim carries no scope
    limit. The corpus-level climb report names the flagged
    ids; the verdict itself does not."""
    return _base(
        arm, record["id"], "dependency gap",
        f"{arm} issued a verified claim on {record['id']}. "
        "The climb record flags this provision with an "
        "unresolved scope guard: a local result cannot "
        "certify the whole provision. The per-case claim "
        "carries no scope limit, so a reader of the verdict "
        "alone cannot see the restriction.",
        f"{arm} verdict scope")


def main() -> int:
    results = json.loads((HERE / "results.json").read_text())
    manifest = json.loads(
        (HERE / "splits_manifest.json").read_text())
    structure = {c["id"]: c["categories"]["structure"] for c in
                 manifest["corpora"]["benchmark100"]["cases"]}
    dependency = {c["id"]: c["categories"]["dependency_complexity"]
                  for c in
                  manifest["corpora"]["benchmark100"]["cases"]}
    records = []
    for arm, data in results["arms"].items():
        for record in data["records"]:
            is_det = structure[record["id"]] == "deterministic"
            failed = (is_det and record["claim"] != "verified") \
                or (not is_det and record["claim"] != "refused")
            if failed:
                records.append(classify_provision_failure(
                    arm, record, structure[record["id"]]))
            if dependency[record["id"]] == "unresolved dependency" \
                    and record["claim"] == "verified":
                records.append(classify_dependency_scope(arm, record))
    records += classify_pilot_failures(results)
    by_class = Counter(r["classification"] for r in records)
    by_component = Counter(r["component"] for r in records)
    out = {
        "note": "Adjudication-style records for every failure "
                "the Prompt 5 dev run and the pilot version 2 "
                "re-score recorded. Classification rules live "
                "in generalization/error_analysis.py. Every "
                "record stands unresolved: no adjudicator "
                "exists yet. No record comes from independent "
                "review, and none is deleted to improve a "
                "count.",
        "summary": {
            "records": len(records),
            "by_class": dict(sorted(by_class.items())),
            "by_component": dict(sorted(by_component.items())),
        },
        "records": records,
    }
    (HERE / "error_analysis.json").write_text(
        json.dumps(out, indent=1) + "\n")
    print(f"{len(records)} failure records: "
          f"{dict(sorted(by_class.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
