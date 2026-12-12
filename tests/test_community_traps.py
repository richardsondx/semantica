"""Community traps: zero-code fixtures under traps/.

A trap file is JSON data, contributed without writing Python or
Lean. This runner is the contract the traps/README.md states:

- kind "refuse": the strict pipeline must return UNSUPPORTED,
  and the compositional pipeline must ground no condition in the
  sentence (refusal, or an opaque-only carry with no grounded
  condition, are the only passing outcomes).
- kind "pair-divergence": both sentences ground under the strict
  pipeline, and their grounded references differ. A pair that
  grounds to the same reference is a failed trap: the divergence
  it names is not being seen.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.compositional import interpret_source_compositional  # noqa: E402
from semantica.grounding import UnsupportedSource, interpret_source  # noqa: E402

TRAPS = sorted((Path(__file__).resolve().parents[1] / "traps").glob("*.json"))


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_trap_files_exist_and_are_well_formed():
    assert TRAPS, "no trap fixtures found"
    for path in TRAPS:
        trap = _load(path)
        assert trap["id"] == path.stem
        assert trap["kind"] in ("refuse", "pair-divergence")
        assert trap["expected"]
        assert len(trap["why"]) >= 20
        assert trap["source_citation"]


def test_refuse_traps_refuse():
    for path in TRAPS:
        trap = _load(path)
        if trap["kind"] != "refuse":
            continue
        try:
            interpret_source(trap["source"])
            raise AssertionError(
                f"{trap['id']}: strict pipeline accepted a trap")
        except UnsupportedSource:
            pass
        try:
            interp = interpret_source_compositional(trap["source"])
        except UnsupportedSource:
            continue
        assert not any(n.kind == "compare" for n in interp.expr.walk()), (
            f"{trap['id']}: compositional pipeline grounded a "
            f"condition in a trap: {interp.expr}")


def test_pair_divergence_traps_diverge():
    for path in TRAPS:
        trap = _load(path)
        if trap["kind"] != "pair-divergence":
            continue
        a = interpret_source(trap["source_a"])
        b = interpret_source(trap["source_b"])
        assert str(a.expr) != str(b.expr), (
            f"{trap['id']}: the pair grounded to the same reference")
