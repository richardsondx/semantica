"""The SCLB-100 completion queue.

The queue covers all 100 manifest topics. Each topic carries
one state, derived from repository facts by this module and
by nothing else:

- drafted: a fixture exists in benchmark_sclb/cases/. The
  fixture was drafted inside the development team. Drafted
  says nothing about independent review.
- source gathered: no fixture exists, and primary source
  material for the topic is recorded in the repository with
  a citation and a hash (today, the disclosed probes in
  benchmark_sclb/probes/).
- awaiting review: a blind assignment for the topic is
  recorded in the review store.
- reviewed: the review store derives the state reviewed or
  adjudicated for the topic.
- unpopulated: none of the above. The manifest entry is all
  the repository holds for the topic.

Holdout topics never rise above unpopulated in this queue.
Their source material is gathered by the external custodian,
and development does not gather it. The queue records what
the custodian needs, and records no gathered source for a
holdout topic even if a probe file were to appear.

Each topic records the source material it needs and the
provenance that material must carry before a fixture can be
drafted from it: the primary source text, its URI, the
SHA-256 of the text, and an audited text status. Review
provenance comes later and comes only from the review store.

Usage:
    python3 benchmark_sclb/completion_queue.py          (write)
    python3 benchmark_sclb/completion_queue.py --check  (drift)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

QUEUE_PATH = HERE / "completion_queue.json"

PROVENANCE_REQUIREMENTS = [
    "primary source text from the official report or the "
    "statute as enacted",
    "source URI recorded beside the text",
    "SHA-256 of the source text recorded beside the text",
    "text status audited against the primary source",
    "two independent blind formalizations before the topic "
    "can count as reviewed",
]


def _source_needed(entry: dict) -> str:
    if entry["expected_regime"] == "EXPECT_REFUSE":
        return (
            "the operative phrase from the decision in "
            f"{entry['name']} ({entry['year']}) that carries "
            f"the challenge ({entry['challenge']}), quoted "
            "from the official report with its page or "
            "paragraph pinpoint")
    return (
        "the provision text at issue in "
        f"{entry['name']} ({entry['year']}), quoted from the "
        "primary source, with the historical version in force "
        f"at the decision date; the topic tests "
        f"{entry['challenge'].lower()}")


def build_queue(manifest: dict, store=None) -> dict:
    cases_dir = HERE / "cases"
    probes_dir = HERE / "probes"
    topics = []
    for entry in manifest["cases"]:
        case_id = entry["id"]
        fixture = entry.get("fixture")
        gathered = None
        if entry["split"] != "holdout":
            probe = probes_dir / f"{case_id}.json"
            if not fixture and probe.exists():
                data = json.loads(probe.read_text())
                gathered = {
                    "location": f"benchmark_sclb/probes/{case_id}.json",
                    "source_uri": data.get("source_uri", ""),
                    "source_sha256": data.get("source_sha256", ""),
                    "note": "disclosed probe material; it informed "
                            "development and is regression material, "
                            "not a review",
                }
        state = "unpopulated"
        if fixture and (cases_dir / Path(fixture).name).exists():
            state = "drafted"
        elif gathered:
            state = "source gathered"
        if store is not None:
            review_state = store.case_state(case_id)
            if review_state in ("reviewed", "adjudicated"):
                state = "reviewed"
            elif review_state == "awaiting_review":
                state = "awaiting review"
        topics.append({
            "id": case_id,
            "number": entry["number"],
            "name": entry["name"],
            "year": entry["year"],
            "citation": entry.get("citation"),
            "split": entry["split"],
            "expected_regime": entry["expected_regime"],
            "challenge": entry["challenge"],
            "state": state,
            "fixture": fixture,
            "source_material_needed": _source_needed(entry),
            "provenance_requirements": PROVENANCE_REQUIREMENTS,
            "source_gathered": gathered,
        })
    counts = {}
    for topic in topics:
        counts[topic["state"]] = counts.get(topic["state"], 0) + 1
    return {
        "corpus": "SCLB-100",
        "topics_total": len(topics),
        "counts_by_state": dict(sorted(counts.items())),
        "topics": topics,
    }


def render(queue: dict) -> str:
    return json.dumps(queue, indent=1, ensure_ascii=False) + "\n"


def load_store():
    from benchmark_sclb.scoring import load_store as _load
    return _load()


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    manifest = json.loads((HERE / "manifest.json").read_text())
    queue = build_queue(manifest, store=load_store())
    text = render(queue)
    if argv == ["--check"]:
        current = QUEUE_PATH.read_text() if QUEUE_PATH.exists() else ""
        if current != text:
            print("completion queue drift: regenerate with "
                  "python3 benchmark_sclb/completion_queue.py")
            return 1
        print("completion queue matches the manifest and the records")
        return 0
    if argv:
        print(__doc__)
        return 2
    QUEUE_PATH.write_text(text)
    digest = hashlib.sha256(text.encode()).hexdigest()
    print(f"wrote {QUEUE_PATH.name}: {queue['topics_total']} topics, "
          f"{queue['counts_by_state']}, sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
