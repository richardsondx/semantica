#!/usr/bin/env python3
"""Compositional coverage measurement over benchmark100.

Runs semantica.compositional.interpret_source_compositional over
all 139 provisions and classifies each:

  grounded     at least one real condition was grounded and no
               clause had to be carried as an opaque slug
  partly       at least one real condition grounded, with one or
               more clauses carried as Opaque predicates
  opaque-only  no real condition grounded; the provision is
               carried entirely as Opaque predicates
  refused      the pipeline could not decompose the provision

This is a coverage measurement, not an accuracy claim: a
"grounded" or "partly" provision has a checkable reference whose
conditions trace to spans, and whose open-textured remainder is
named as Opaque instead of being silently dropped. The strict
pipeline's numbers (2 of 139) stand separately in RESULTS.md and
are not changed by this run.

    python benchmark100/run_compositional.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0]))

from semantica.compositional import interpret_source_compositional
from semantica.grounding import UnsupportedSource


def main() -> int:
    data = json.loads((HERE / "provisions100.json").read_text())
    counts = {"grounded": 0, "partly": 0, "opaque-only": 0, "refused": 0}
    rows = []
    for p in data["provisions"]:
        try:
            interp = interpret_source_compositional(p["text_en"])
        except UnsupportedSource as e:
            counts["refused"] += 1
            rows.append((p["id"], "refused", str(e)[:90]))
            continue
        has_condition = any(n.kind == "compare"
                            for n in interp.expr.walk())
        has_opaque_slug = any("Opaque clause" in note
                              for note in interp.notes)
        if has_condition and not has_opaque_slug:
            cls = "grounded"
        elif has_condition:
            cls = "partly"
        else:
            cls = "opaque-only"
        counts[cls] += 1
        rows.append((p["id"], cls, str(interp.expr)[:90]))
    total = sum(counts.values())
    covered = counts["grounded"] + counts["partly"]
    print(f"compositional coverage over {total} provisions:")
    for k, v in counts.items():
        print(f"  {k}: {v}")
    print(f"  with at least one grounded condition: {covered}/{total} "
          f"({100 * covered / total:.0f}%)")
    out = ["# Compositional coverage (Milestone 4, climb update "
           "Dec 11, 2026)", "",
           "Produced by run_compositional.py. Classes: grounded = at "
           "least one real condition, nothing carried as an opaque "
           "slug; partly = conditions grounded plus opaque clauses "
           "carried; opaque-only = carried entirely as Opaque; "
           "refused = not decomposable.", "",
           "The climb update: grounding now runs through declared "
           "phrase maps (semantica/phrase_maps.py and its per-chunk "
           "companions), which standardize predicate names, blank "
           "rule heads and subjects as scaffolding, declare integer "
           "domains for new variables, name negated predicates, and "
           "declare conditional heads whose claim form is a "
           "disjunction or an unless. Clause-scoped modality binds "
           "per 'but' segment, an unless exception carries the "
           "provision's force on its base, and the kernel compares "
           "modal subterms inside compound claims by force and "
           "canonical content. The climb standard and its results "
           "are in CLIMB.md: a provision counts only when its "
           "pre-registered faithful model verifies and every "
           "mutation is refuted.", "",
           f"- grounded: {counts['grounded']}",
           f"- partly: {counts['partly']}",
           f"- opaque-only: {counts['opaque-only']}",
           f"- refused: {counts['refused']}",
           f"- with at least one grounded condition: {covered}/{total}",
           "", "## Per-provision", ""]
    for pid, cls, detail in rows:
        out.append(f"- {pid}: {cls} ({detail})")
    (HERE / "COMPOSITIONAL.md").write_text("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
