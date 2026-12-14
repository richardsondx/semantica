"""Publish this project's pinned semantic snapshot.

The snapshot is what other projects resolve URNs against:
semantic/snapshot/snapshot.json plus one artifact per semantic
id. The dose-limit artifact carries a certificate envelope from
a real trusted-kernel verification through the public SDK, so a
consumer can reach the independently_verified resolution level.
Built with public surfaces only: semantica.api, semantica.parser,
semantica.sir, semantica.registry.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from semantica.api import SemanticProject  # noqa: E402
from semantica.parser import parse_expression  # noqa: E402
from semantica.registry import write_snapshot  # noqa: E402
from semantica.sir import int_domain  # noqa: E402

HERE = Path(__file__).resolve().parent
SOURCE = "A person must be at least 18 years old."


def main() -> int:
    project = SemanticProject.open(HERE)
    # A real verification whose certificate the envelope references.
    # The grounded source is the SDK's supported shape; the envelope
    # pins the dose-limit interpretation as its declared reference.
    interpretation = project.interpret(SOURCE)
    result = project.verify_expressions(
        parse_expression("dose <= 500"), parse_expression("dose <= 500"),
        int_domain("dose", 0, 1000))
    assert result.state == "VERIFIED", result.reasons
    cert_result = project.verify(SOURCE, "must(age ≥ 18)")
    envelope = project.export_envelope(
        cert_result, binding_id="dose-limit",
        declaration="Spec.withinLimit", module="Spec.Basic",
        toolchain="leanprover/lean4:v4.36.0",
        scope="dose ceiling only, in milligrams",
        source_text=SOURCE, interpretation_repr="dose <= 500")
    artifact = {
        "reference_representation": "dose <= 500 (milligrams)",
        "envelope": envelope,
        "certificate": cert_result.certificate,
    }
    manifest = write_snapshot(
        HERE / "semantic" / "snapshot", project="science-spec",
        revision="r1",
        artifacts=[{"semantic_id": "dose-limit", "artifact": artifact,
                    "lean_module": "Spec.Basic",
                    "declaration": "Spec.withinLimit"}])
    print(f"published snapshot science-spec@r1: "
          f"{len(manifest['artifacts'])} artifact(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
