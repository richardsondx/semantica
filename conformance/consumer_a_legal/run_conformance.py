"""Consumer A (legal: a residential lease) conformance run.

Uses only the public Semantica surfaces via conformance/runner.py.
Run: python3 run_conformance.py  (from the Semantica checkout, or
with the checkout's package on sys.path; the Lean exporter is
checkout-declared, see PACKAGING.md).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from runner import run  # noqa: E402

CONFIG = {
    "here": Path(__file__).resolve().parent,
    "grounded": {
        "module": "Lease.Rules",
        "declaration": "Lease.Rules.eligibleTenant",
        "source": "A person must be at least 18 years old.",
        "model_text": "must(age ≥ 18)",
        "wrong_model_text": "must(age > 18)",
        "counterexample": {"age": 18},
        "binding_id": "lease.eligibility",
        "scope": "tenant age eligibility only",
    },
    "sir_checks": [
        {"id": "rent-floor", "module": "Lease.Rules",
         "declaration": "Lease.Rules.rentAtLeast", "var": "rent",
         "lo": 0, "hi": 3000, "reference": "rent >= 1200",
         "wrong": "rent >= 1500", "counterexample": {"rent": 1200},
         "scope": "monthly rent floor, dollars"},
        {"id": "notice-deadline", "module": "Lease.Rules",
         "declaration": "Lease.Rules.noticeTimely", "var": "days",
         "lo": 0, "hi": 90, "reference": "days >= 30",
         "wrong": "days >= 31", "counterexample": {"days": 30},
         "scope": "notice deadline, days"},
        {"id": "maintenance-dose", "module": "Lease.Rules",
         "declaration": "Lease.Rules.maintenanceDoseOk", "var": "dose",
         "lo": 0, "hi": 1000, "reference": "dose <= 500",
         "wrong": "dose <= 450", "counterexample": {"dose": 500},
         "scope": "maintenance chemical dose ceiling, milligrams"},
    ],
    "competing": {"var": "age", "lo": 0, "hi": 150,
                  "first": "age >= 18", "second": "age >= 21",
                  "counterexample": {"age": 18}},
    "unsupported": {"module": "Lease.Rules",
                    "declaration": "Lease.Rules.totalRent"},
    "workflow_bindings": ["lease.status-adapter", "lease.status-native"],
    "cross_project": {
        "urn": "urn:semantica:science-spec:dose-limit@r1",
        "snapshot": "../consumer_c_science/semantic/snapshot",
        "expected_level": "independently_verified",
        "expected_verified": True,
        "bumped_revision": "r2",
    },
}

if __name__ == "__main__":
    raise SystemExit(run(CONFIG))
