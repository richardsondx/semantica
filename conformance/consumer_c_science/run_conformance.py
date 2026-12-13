"""Consumer C (science/engineering: a dosing specification)
conformance run. Uses only the public Semantica surfaces via
conformance/runner.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from runner import run  # noqa: E402

CONFIG = {
    "here": Path(__file__).resolve().parent,
    "sir_checks": [
        {"id": "dose-limit", "module": "Spec.Basic",
         "declaration": "Spec.withinLimit", "var": "dose",
         "lo": 0, "hi": 1000, "reference": "dose <= 500",
         "wrong": "dose <= 450", "counterexample": {"dose": 500},
         "scope": "dose ceiling only, in milligrams"},
    ],
    "competing": {"var": "dose", "lo": 0, "hi": 1000,
                  "first": "dose <= 500", "second": "dose <= 250",
                  "counterexample": {"dose": 251}},
    "unsupported": {"module": "Spec.Basic",
                    "declaration": "Spec.doseInGrams"},
    "workflow_bindings": ["spec.band-adapter", "spec.band-native"],
}

if __name__ == "__main__":
    raise SystemExit(run(CONFIG))
