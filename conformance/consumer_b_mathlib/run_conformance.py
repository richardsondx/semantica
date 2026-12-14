"""Consumer B (Mathlib project) conformance run. Uses only the
public Semantica surfaces via conformance/runner.py.

Setup (one time): `lake update && lake exe cache get` in this
directory, so the pinned Mathlib v4.36.0 dependency is present
with its prebuilt oleans."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from runner import run  # noqa: E402

CONFIG = {
    "here": Path(__file__).resolve().parent,
    "sir_checks": [
        {"id": "at-least-two", "module": "MathConsumer.Basic",
         "declaration": "MathConsumer.Basic.atLeastTwo", "var": "n",
         "lo": 0, "hi": 20, "reference": "n >= 2",
         "wrong": "n >= 3", "counterexample": {"n": 2},
         "scope": "threshold predicate only"},
    ],
    "competing": {"var": "n", "lo": 0, "hi": 20,
                  "first": "n >= 2", "second": "n >= 3",
                  "counterexample": {"n": 2}},
    "unsupported": {"module": "MathConsumer.Even",
                    "declaration": "MathConsumer.Even.doubleExists"},
    "workflow_bindings": ["mathlib.even-native"],
}

if __name__ == "__main__":
    raise SystemExit(run(CONFIG))
