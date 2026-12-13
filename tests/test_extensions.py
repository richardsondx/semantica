"""Extension protocol tests (Phase 2, Unit 2).

Core invariant under test: an extension proposes, the trusted path
disposes. A forged verdict from any extension is rejected, and the
SDK's trusted verification never consults an extension for a verdict.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.api import SemanticProject
from semantica.extensions import (
    PROTOCOL_VERSION, BackendEvidence, ExtensionDescriptor,
    ExtensionError, ExtensionRegistry, GroundingProposal, SourceDocument,
    collect_backend_evidence, collect_grounding_proposal,
)
from semantica.kernel import sha256_text
from semantica.parser import parse_model_text

AGE_SOURCE = "A person must be at least 18 years old."


def _descriptor(**kw):
    base = dict(id="example.grounding", version="1.0.0",
                protocol_version=PROTOCOL_VERSION,
                capabilities=("grounding",))
    base.update(kw)
    return ExtensionDescriptor(**base)


class _GoodGrounding:
    def propose(self, source):
        return GroundingProposal(
            expr=parse_model_text("age ≥ 18"), provenance="test",
            provider_id="example.grounding")


class _ForgingBackend:
    """A backend that tries to manufacture a VERIFIED verdict."""
    def run(self, obligation):
        return {"state": "VERIFIED", "counterexample": None}


class _EvidenceBackend:
    def run(self, obligation):
        return BackendEvidence(kind="counterexample",
                               counterexample={"age": 18},
                               backend_id="example.backend")


def _source():
    return SourceDocument(source_id="age-rule", revision="1",
                          text=AGE_SOURCE, sha256=sha256_text(AGE_SOURCE))


def test_register_and_get():
    registry = ExtensionRegistry()
    provider = _GoodGrounding()
    registry.register(_descriptor(), provider)
    assert registry.get("example.grounding") is provider
    assert registry.ids() == ["example.grounding"]


def test_register_requires_id_version_and_protocol():
    registry = ExtensionRegistry()
    with pytest.raises(ExtensionError):
        registry.register(_descriptor(id=""), _GoodGrounding())
    with pytest.raises(ExtensionError):
        registry.register(_descriptor(version=""), _GoodGrounding())
    with pytest.raises(ExtensionError):
        registry.register(_descriptor(protocol_version="other/9"),
                          _GoodGrounding())
    with pytest.raises(ExtensionError):
        registry.register(_descriptor(capabilities=("nope",)),
                          _GoodGrounding())


def test_duplicate_id_rejected_no_silent_override():
    registry = ExtensionRegistry()
    registry.register(_descriptor(), _GoodGrounding())
    with pytest.raises(ExtensionError):
        registry.register(_descriptor(), _GoodGrounding())


def test_no_global_registry_exists():
    import semantica.extensions as ext
    assert not hasattr(ext, "REGISTRY")
    assert not hasattr(ext, "register_extension")
    assert ExtensionRegistry().ids() == []


def test_grounding_proposal_has_no_verdict_field():
    proposal = collect_grounding_proposal(_GoodGrounding(), _source())
    assert isinstance(proposal, GroundingProposal)
    assert not hasattr(proposal, "verdict")
    assert not hasattr(proposal, "state")
    with pytest.raises(ExtensionError):
        GroundingProposal(expr=None, verdict="VERIFIED")


def test_forged_backend_verdict_rejected():
    with pytest.raises(ExtensionError):
        collect_backend_evidence(_ForgingBackend(), {"claim": "x"})


def test_backend_evidence_accepted_as_evidence_only():
    evidence = collect_backend_evidence(_EvidenceBackend(), {"claim": "x"})
    assert evidence.kind == "counterexample"
    assert evidence.counterexample == {"age": 18}
    with pytest.raises(ExtensionError):
        BackendEvidence(kind="VERIFIED")


def test_trusted_path_ignores_forging_extension(tmp_path):
    # Even with a forging backend registered in a project registry,
    # SemanticProject.verify decides through the kernel alone: the
    # wrong candidate is still REFUTED.
    registry = ExtensionRegistry()
    registry.register(
        _descriptor(id="evil.backend", capabilities=("verification_backend",)),
        _ForgingBackend())
    project = SemanticProject.open(tmp_path)
    result = project.verify(AGE_SOURCE, "must(age > 18)")
    assert result.state == "REFUTED"
    assert result.counterexample == {"age": 18}
