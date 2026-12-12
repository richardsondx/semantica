"""Declarative rule packs: grounding rules as data, with tests.

A rule pack is a JSON file under `rules/`. It declares, in plain
data, one grounding construct:

- `rule_id`: the pack's name. It does not change once merged.
- `premise`: one or two plain sentences stating the interpretive
  step a reader must accept for the pack to be sound. The premise
  is printed on certificates that use the pack's construct.
- `positive`: statutory spans the construct must ground. Each
  entry is {source, model, via}, where `via` names the pipeline
  that must ground it ("strict" or "compositional") and `model`
  is the formal statement, in Semantica model syntax, that the
  grounded reference must be equivalent to.
- `negative_traps`: spans the named pipeline must return
  UNSUPPORTED on. Each entry is {source, why, via}.
- `mutations`: faulty models of a positive source. Each entry is
  {source, model, why, via}; the kernel must REFUTE the model
  against the grounded reference.

This module loads and validates packs, and runs them. It adds no
grounding power of its own: a pack passes only when the pipelines
themselves ground, refuse, and refute as declared. A pack that
declares a positive the pipeline cannot ground fails, and the
fix is in the pipeline or the pack, never in this runner.
"""
from __future__ import annotations

import json
from pathlib import Path

from .compositional import interpret_source_compositional
from .grounding import UnsupportedSource, interpret_source
from .kernel import check_equivalence
from .parser import parse_expression

PIPELINES = {
    "strict": interpret_source,
    "compositional": interpret_source_compositional,
}

_PACK_FIELDS = {"rule_id", "premise", "positive", "negative_traps",
                "mutations"}
_ENTRY_FIELDS = {
    "positive": {"source", "model", "via"},
    "negative_traps": {"source", "why", "via"},
    "mutations": {"source", "model", "why", "via"},
}


def default_rules_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "rules"


def load_packs(rules_dir: Path | None = None) -> list[dict]:
    """Load every *.json pack under rules/<lang>/, sorted by path.

    Only two-letter language directories (en, fr, ...) hold packs.
    Other data directories under rules/ (canons/, readings/) use
    their own schemas and are not packs.
    """
    rules_dir = rules_dir or default_rules_dir()
    packs = []
    lang_dirs = [d for d in sorted(rules_dir.iterdir())
                 if d.is_dir() and len(d.name) == 2]
    for path in sorted(p for d in lang_dirs for p in d.glob("*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        pack["_path"] = str(path.relative_to(rules_dir.parent))
        packs.append(pack)
    return packs


def validate_pack(pack: dict) -> list[str]:
    """Schema problems in one pack. Empty list means valid."""
    problems = []
    missing = _PACK_FIELDS - set(pack)
    if missing:
        problems.append(f"missing fields: {sorted(missing)}")
        return problems
    if not isinstance(pack["rule_id"], str) or not pack["rule_id"]:
        problems.append("rule_id must be a non-empty string")
    if not isinstance(pack["premise"], str) or len(pack["premise"]) < 20:
        problems.append("premise must state the interpretive step "
                        "in at least 20 characters")
    for section, fields in _ENTRY_FIELDS.items():
        entries = pack[section]
        if not isinstance(entries, list) or not entries:
            problems.append(f"{section} must be a non-empty list")
            continue
        for i, entry in enumerate(entries):
            if set(entry) != fields:
                problems.append(
                    f"{section}[{i}] fields must be {sorted(fields)}, "
                    f"got {sorted(entry)}")
                continue
            if entry["via"] not in PIPELINES:
                problems.append(
                    f"{section}[{i}] via must be one of "
                    f"{sorted(PIPELINES)}")
            for key in fields - {"via"}:
                if not isinstance(entry[key], str) or not entry[key]:
                    problems.append(
                        f"{section}[{i}] {key} must be a non-empty "
                        "string")
    positives = {e["source"] for e in pack["positive"]}
    for i, entry in enumerate(pack["mutations"]):
        if entry["source"] not in positives:
            problems.append(
                f"mutations[{i}] source is not one of the pack's "
                "positive sources")
    return problems


def run_pack(pack: dict) -> list[str]:
    """Run one pack against the pipelines. Returns failures."""
    failures = []
    rid = pack.get("rule_id", "?")
    for entry in pack["positive"]:
        fn = PIPELINES[entry["via"]]
        try:
            interp = fn(entry["source"])
        except UnsupportedSource as e:
            failures.append(
                f"{rid} positive via {entry['via']} did not ground: "
                f"{entry['source']!r} ({e})")
            continue
        result = check_equivalence(
            interp.expr, parse_expression(entry["model"]),
            interp.domain, [])
        if result.state != "VERIFIED":
            failures.append(
                f"{rid} positive via {entry['via']} grounded to "
                f"{interp.expr}, not equivalent to declared model "
                f"{entry['model']!r} (kernel: {result.state})")
    for entry in pack["negative_traps"]:
        fn = PIPELINES[entry["via"]]
        try:
            interp = fn(entry["source"])
        except UnsupportedSource:
            continue
        failures.append(
            f"{rid} trap via {entry['via']} was accepted as "
            f"{interp.expr}: {entry['source']!r} ({entry['why']})")
    for entry in pack["mutations"]:
        fn = PIPELINES[entry["via"]]
        try:
            interp = fn(entry["source"])
        except UnsupportedSource as e:
            failures.append(
                f"{rid} mutation source did not ground via "
                f"{entry['via']}: {entry['source']!r} ({e})")
            continue
        result = check_equivalence(
            interp.expr, parse_expression(entry["model"]),
            interp.domain, [])
        if result.state != "REFUTED":
            failures.append(
                f"{rid} mutation was not refuted (kernel: "
                f"{result.state}): {entry['model']!r} "
                f"({entry['why']})")
    return failures
