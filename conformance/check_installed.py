"""Installed-package smoke check for the conformance consumers.

Run with the Python of a venv where the built Semantica wheel was
installed, from OUTSIDE the checkout (or with the checkout off
sys.path). It exercises, through the installed package only:
the SDK verify path, binding manifest validation for each
consumer, the extension registry, envelope replay, and the
cross-project URN resolver against Consumer C's snapshot.

    cd conformance/consumer_a_legal
    /path/to/venv/bin/python ../check_installed.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    import semantica
    from semantica.api import SemanticProject
    from semantica.binding import load_bindings
    from semantica.extensions import (
        ExtensionDescriptor, ExtensionRegistry)
    from semantica.registry import resolve_dependency

    failures = []

    def check(name, ok, detail):
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
        if not ok:
            failures.append(name)

    check("installed-package-location",
          "site-packages" in semantica.__file__,
          semantica.__file__)

    project = SemanticProject.open(HERE / "consumer_a_legal")
    result = project.verify("A person must be at least 18 years old.",
                            "must(age ≥ 18)")
    check("sdk-verify", result.state == "VERIFIED",
          f"state={result.state} protocol="
          f"{__import__('semantica.api', fromlist=['SDK_PROTOCOL_VERSION']).SDK_PROTOCOL_VERSION}")

    for consumer in ("consumer_a_legal", "consumer_b_mathlib",
                     "consumer_c_science"):
        bindings = load_bindings(
            HERE / consumer / "semantic" / "bindings.json")
        check(f"binding-validation-{consumer}", len(bindings) >= 1,
              f"{len(bindings)} bindings")

    registry = ExtensionRegistry()
    registry.register(ExtensionDescriptor(
        id="conformance-smoke", version="1",
        protocol_version="semantica-extension/1",
        capabilities=("source",)), object())
    check("extension-registry", registry.ids() == ["conformance-smoke"],
          f"ids={registry.ids()}")

    envelope = project.export_envelope(
        result, binding_id="smoke", declaration="Smoke.check",
        source_text="A person must be at least 18 years old.",
        interpretation_repr="must(age ≥ 18)")
    ok, problems = project.replay_envelope(envelope)
    check("envelope-replay", ok and not problems,
          f"ok={ok} problems={problems}")

    resolved = resolve_dependency(
        "urn:semantica:science-spec:dose-limit@r1",
        HERE / "consumer_c_science" / "semantic" / "snapshot")
    check("urn-resolution", resolved["level"] == "independently_verified"
          and resolved["verified"] is True,
          f"level={resolved['level']} verified={resolved['verified']}")

    print(json.dumps({"all_passed": not failures, "failures": failures}))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
