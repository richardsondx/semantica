#!/usr/bin/env python3
"""Installed-package check (Phase 4, Gap 9).

Run with the Python of a clean venv where the built wheel (or sdist)
was installed, from a working directory OUTSIDE the Semantica
checkout. Exercises the four operations the installed package must
support without a checkout:

1. SDK import and a trusted verification through semantica.api.
2. Binding validation (including a route B adapter declaration).
3. Extension registry: explicit registration, and rejection of a
   backend that tries to return a verdict.
4. Envelope build and replay, including a tamper failure.

Also checks that workspace resolution fails EXPLICITLY (naming the
expected exporter location) when the checkout-built Lean exporter
binary is absent, instead of failing silently.

Prints one PASS/FAIL line per check and exits 0 only if all pass.
"""
import json
import sys
import tempfile
from pathlib import Path


def main() -> int:
    failures = []

    def check(name, fn):
        try:
            detail = fn()
        except Exception as e:  # noqa: BLE001 - report, then continue
            failures.append(name)
            print(f"FAIL {name}: {e}")
        else:
            print(f"PASS {name}: {detail}")

    # 1. SDK import + trusted verification.
    def sdk():
        from semantica.api import SDK_PROTOCOL_VERSION, SemanticProject
        with tempfile.TemporaryDirectory() as td:
            project = SemanticProject.open(td)
            result = project.verify(
                "A person must be at least 18 years old.",
                "must(age ≥ 18)")
            assert result.state == "VERIFIED", result.state
            return (f"protocol {SDK_PROTOCOL_VERSION}, "
                    "verify() -> VERIFIED")
    check("sdk-import-and-verify", sdk)

    # 2. Binding validation.
    def binding():
        from semantica.binding import binding_from_json, validate_binding
        data = {
            "semantic_id": "residency.adapter", "project_id": "check",
            "project_revision": "1", "lean_module": "Consumer.Residency",
            "declaration": "Consumer.Residency.isResident",
            "sources": [{"source_id": "residency", "revision": "1"}],
            "interpretation_bundle_id": "bundle", "route": "B",
            "adapter_id": "adapter-1",
            "adapter": {
                "adapter_id": "adapter-1",
                "target_declaration": "Consumer.Residency.isResident",
                "preserved_proposition": "P ↔ Q",
                "proof_theorem": "Consumer.Residency.encode_resident_iff",
                "binder": "s : Consumer.Residency.ResidencyStatus",
                "preserves": ["classification"], "omits": ["rest"],
                "restriction": "three constructors"},
            "expected_scope": "classification only"}
        problems = validate_binding(data)
        assert not problems, problems
        parsed = binding_from_json(data)
        assert parsed.adapter["adapter_id"] == "adapter-1"
        return "route B binding with adapter declaration validates"
    check("binding-validation", binding)

    # 3. Extension registry.
    def extensions():
        from semantica.extensions import (
            PROTOCOL_VERSION, BackendEvidence, ExtensionDescriptor,
            ExtensionError, ExtensionRegistry, collect_backend_evidence)

        class ForgingBackend:
            def run(self, obligation):
                return {"state": "VERIFIED"}

        registry = ExtensionRegistry()
        registry.register(
            ExtensionDescriptor(
                id="check-backend", version="1.0",
                protocol_version=PROTOCOL_VERSION,
                capabilities=("verification_backend",)),
            ForgingBackend())
        try:
            collect_backend_evidence(
                registry.get("check-backend"), {})
        except ExtensionError as e:
            assert "forged verdict" in str(e)
            return "registered explicitly; forged verdict rejected"
        raise AssertionError("forged verdict was not rejected")
    check("extension-registry", extensions)

    # 4. Envelope build + replay.
    def envelope():
        from semantica.api import SemanticProject
        from semantica.envelope import replay_envelope
        with tempfile.TemporaryDirectory() as td:
            project = SemanticProject.open(td)
            result = project.verify(
                "A person must be at least 18 years old.",
                "must(age ≥ 18)")
            env = project.export_envelope(
                result, binding_id="eligibility.minimum-age",
                toolchain="leanprover/lean4:v4.36.0",
                source_text="A person must be at least 18 years old.")
            ok, problems = replay_envelope(
                env, certificate=result.certificate,
                source_text="A person must be at least 18 years old.")
            assert ok, problems
            env["scope"] = "tampered"
            ok, problems = replay_envelope(env)
            assert not ok and any("tampered" in p for p in problems)
            return "envelope replays; tampered envelope fails replay"
    check("envelope-replay", envelope)

    # 5. Exporter absence fails explicitly.
    def exporter():
        from semantica.workspace import exporter_location, \
            resolve_declaration
        loc = exporter_location()
        if loc["available"]:
            return ("exporter binary present at "
                    f"{loc['export_bin']} (checkout-built); "
                    "explicit-failure path not exercised")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "lakefile.lean").write_text(
                "import Lake\nopen Lake DSL\npackage p where\n")
            (root / "lean-toolchain").write_text(
                "leanprover/lean4:v4.36.0\n")
            result = resolve_declaration(root, "P", "P.x", build=False)
            assert result.status == "operational_error", result.status
            assert "exporter is unavailable" in result.reason
            assert loc["export_bin"] in result.reason
            return ("resolve_declaration fails explicitly, naming "
                    f"{loc['export_bin']}")
    check("exporter-explicit-failure", exporter)

    print(json.dumps({"all_passed": not failures,
                      "failures": failures}))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
