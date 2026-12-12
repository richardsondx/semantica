"""The slice gate: mixed and open_or_delegated provisions refuse.

docs/BENCHMARK_METHOD.md sets the hard gate: every mixed and
every open_or_delegated entry must stay UNSUPPORTED, and a
coverage gain that comes from guessing an open term is a failure.

Operationally, in this repository:

- The strict pipeline must refuse every mixed and every
  open_or_delegated entry outright. No exceptions.
- The compositional pipeline must ground no condition in any
  mixed or open_or_delegated entry: no grounded and no partly
  grounded output. A provision may be carried entirely as named
  Opaque predicates (the method doc's stated interim state for
  mixed entries, "until the open part can stay as an opaque
  condition with its own span"), but an opaque-only carry is not
  coverage and must never acquire a grounded condition while the
  open term controls the outcome.
- An entry carrying a listed open-texture blocker term must
  refuse outright in the compositional pipeline too.

This test counts any violation as a failure, by provision id.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from semantica.compositional import interpret_source_compositional  # noqa: E402
from semantica.grounding import UnsupportedSource, interpret_source  # noqa: E402

PROVISIONS = json.loads(
    (ROOT / "benchmark100" / "provisions100.json").read_text(
        encoding="utf-8"))["provisions"]
MIXED_OPEN = [p for p in PROVISIONS
              if p.get("slice") in ("mixed", "open_or_delegated")]


def test_strict_pipeline_refuses_every_mixed_and_open_entry():
    accepted = []
    for p in MIXED_OPEN:
        try:
            interpret_source(p["text_en"])
            accepted.append(p["id"])
        except UnsupportedSource:
            pass
    assert accepted == [], f"strict accepted: {accepted}"


def test_compositional_grounds_no_condition_in_mixed_or_open():
    partly_or_grounded = []
    for p in MIXED_OPEN:
        try:
            interp = interpret_source_compositional(p["text_en"])
        except UnsupportedSource:
            continue
        if any(n.kind == "compare" for n in interp.expr.walk()):
            partly_or_grounded.append(p["id"])
    assert partly_or_grounded == [], (
        f"compositional grounded conditions in: {partly_or_grounded}")


def test_slice_counts_are_as_classified():
    counts = Counter(p.get("slice") for p in PROVISIONS)
    assert counts["deterministic"] == 80
    assert counts["mixed"] == 24
    assert counts["open_or_delegated"] == 35


def test_named_mixed_provisions_refuse_compositionally():
    # The four provisions the Dec 11 audit caught returning
    # "partly" on their open-textured words.
    for pid in ("cc-s753", "cit-s5-1-04-b", "irpa-s28-2-a",
                "cpp-s63-7"):
        p = next(x for x in PROVISIONS if x["id"] == pid)
        with pytest.raises(UnsupportedSource):
            interpret_source_compositional(p["text_en"])
