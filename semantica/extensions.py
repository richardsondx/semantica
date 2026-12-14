"""Extension protocol for Semantica (Phase 2, Unit 2).

Extensions propose; the trusted verification path disposes.

Every interface here supplies data, interpretations, evidence, or
proof artifacts. None of them can issue a verdict:

- ``GroundingProvider`` returns a ``GroundingProposal``, a type with
  no verdict field. Constructing one with a verdict raises.
- ``VerificationBackend`` returns ``BackendEvidence`` (proof
  evidence, a counterexample, or an operational failure). A backend
  that returns a verdict-shaped value is rejected by
  ``collect_backend_evidence``.
- The only path to a state such as VERIFIED is the trusted kernel /
  certificate code, reached through ``semantica.api``.

Registration is explicit: an ``ExtensionRegistry`` instance created
by the project, entries added one by one with a unique id, a
version, a protocol-compatibility declaration, and declared
capabilities. There is no global registry, no auto-discovery, and
no auto-execution of unknown extensions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from .sir import Expr

PROTOCOL_VERSION = "semantica-extension/1"

CAPABILITIES = (
    "source", "grounding", "type_adapter", "interpretation_policy",
    "authority", "dependency_resolution", "verification_backend",
    "reporter",
)


class ExtensionError(ValueError):
    """An extension or registration violates the protocol."""


# ---------------------------------------------------------------------
# Data an extension may supply
# ---------------------------------------------------------------------

@dataclass(frozen=True)
class SourceDocument:
    """A versioned source document from a SourceProvider."""
    source_id: str
    revision: str
    text: str
    sha256: str
    language: str = ""
    effective_from: str | None = None
    effective_until: str | None = None


@dataclass
class GroundingProposal:
    """A candidate interpretation proposed by a GroundingProvider.

    Deliberately has no verdict/state field: a proposal is input to
    the trusted path, never a result. Passing a verdict raises.
    """
    expr: Expr | None
    evidence_spans: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    unresolved: list = field(default_factory=list)
    provenance: str = ""
    provider_id: str = ""

    def __init__(self, expr=None, evidence_spans=None, assumptions=None,
                 unresolved=None, provenance="", provider_id="", **kw):
        if kw:
            raise ExtensionError(
                f"GroundingProposal accepts no verdict-like fields; "
                f"got {sorted(kw)}. A grounding provider proposes an "
                "interpretation, the trusted kernel decides it.")
        self.expr = expr
        self.evidence_spans = list(evidence_spans or [])
        self.assumptions = list(assumptions or [])
        self.unresolved = list(unresolved or [])
        self.provenance = provenance
        self.provider_id = provider_id


@dataclass(frozen=True)
class AdapterDeclaration:
    """What a SemanticTypeAdapter claims, stated explicitly."""
    adapter_id: str
    preserved: list = field(default_factory=list)   # properties preserved
    omitted: list = field(default_factory=list)     # information omitted
    restrictions: list = field(default_factory=list)  # domain restrictions
    proof_reference: str | None = None  # Lean theorem identity, route B


@dataclass(frozen=True)
class BackendEvidence:
    """What a VerificationBackend may return. Exactly one kind:
    ``proof`` (proof evidence), ``counterexample`` (a world), or
    ``operational_failure`` (the backend could not run). A backend
    result is evidence for the trusted verifier, never a verdict."""
    kind: str
    proof: dict | None = None
    counterexample: dict | None = None
    failure: str | None = None
    backend_id: str = ""

    def __post_init__(self):
        fields = {"proof": self.proof, "counterexample": self.counterexample,
                  "operational_failure": self.failure}
        if self.kind not in fields or [k for k, v in fields.items() if v is not None] != [self.kind]:
            raise ExtensionError("backend requires exactly one matching evidence payload")
        if self.kind == "proof" and (not isinstance(self.proof, dict) or
                                     not self.proof or
                                     {"verdict", "state", "result", "envelope"} & self.proof.keys()):
            raise ExtensionError("expected proof evidence, not an asserted result or envelope")
        if self.kind == "counterexample" and not isinstance(self.counterexample, dict):
            raise ExtensionError("counterexample must be a world")
        if self.kind == "operational_failure" and not (isinstance(self.failure, str) and self.failure):
            raise ExtensionError("operational failure must explain the cause")


# ---------------------------------------------------------------------
# Extension interfaces (structural protocols)
# ---------------------------------------------------------------------

@runtime_checkable
class SourceProvider(Protocol):
    """Supplies versioned source documents and local snapshots."""
    def fetch(self, source_id: str, revision: str) -> SourceDocument: ...


@runtime_checkable
class GroundingProvider(Protocol):
    """Proposes candidate interpretations. Must never issue verdicts."""
    def propose(self, source: SourceDocument) -> GroundingProposal: ...


@runtime_checkable
class SemanticTypeAdapter(Protocol):
    """Connects project types to semantic representations."""
    def declaration(self) -> AdapterDeclaration: ...
    def encode(self, value) -> Expr: ...


@runtime_checkable
class InterpretationPolicy(Protocol):
    """Named, versioned interpretation principles."""
    policy_id: str
    version: str
    def principles(self) -> list: ...


@runtime_checkable
class AuthorityProvider(Protocol):
    """Supplies domain authority material and relationships."""
    def authorities_for(self, source_id: str) -> list: ...


@runtime_checkable
class DependencyResolver(Protocol):
    """Resolves semantic references to pinned versioned artifacts.

    Resolution levels: identified, retrieved, meaning_declared,
    formally_linked, independently_verified, unresolved. Retrieval
    alone is not semantic resolution."""
    def resolve(self, reference: str) -> dict: ...


@runtime_checkable
class VerificationBackend(Protocol):
    """Executes one explicit verification obligation and returns
    evidence, a counterexample, or an operational failure."""
    def run(self, obligation: dict) -> BackendEvidence: ...


@runtime_checkable
class Reporter(Protocol):
    """Renders verified result artifacts. Must never alter a
    certificate or upgrade a status."""
    def render(self, result) -> str: ...


# ---------------------------------------------------------------------
# Explicit registration
# ---------------------------------------------------------------------

@dataclass(frozen=True)
class ExtensionDescriptor:
    id: str
    version: str
    protocol_version: str
    capabilities: tuple = ()
    dependencies: tuple = ()
    fingerprint: str = ""
    config_schema: dict | None = None

    def validate(self) -> None:
        if not self.id or not isinstance(self.id, str):
            raise ExtensionError("extension requires a non-empty id")
        if not isinstance(self.version, str) or not self.version:
            raise ExtensionError(f"extension {self.id!r} requires a version")
        if self.protocol_version != PROTOCOL_VERSION:
            raise ExtensionError(
                f"extension {self.id!r} declares protocol "
                f"{self.protocol_version!r}, this Semantica speaks "
                f"{PROTOCOL_VERSION!r}")
        unknown = set(self.capabilities) - set(CAPABILITIES)
        if unknown:
            raise ExtensionError(
                f"extension {self.id!r} declares unknown capabilities: "
                f"{sorted(unknown)}")


class ExtensionRegistry:
    """An explicit, per-project registry. Nothing is registered by
    import side effect, discovery, or convention."""

    def __init__(self):
        self._entries: dict = {}

    def register(self, descriptor: ExtensionDescriptor, instance) -> None:
        descriptor.validate()
        if instance is None:
            raise ExtensionError(
                f"extension {descriptor.id!r} registered with no instance")
        if descriptor.id in self._entries:
            raise ExtensionError(
                f"duplicate extension id in this workspace: {descriptor.id!r}")
        for pin in descriptor.dependencies:
            if not isinstance(pin, str):
                raise ExtensionError("expected extension dependency id@version")
            name, sep, version = pin.partition("@")
            if not sep or name not in self._entries or self.descriptor(name).version != version:
                raise ExtensionError(f"missing or incompatible extension dependency: {pin}")
        methods = {"source": ("fetch",), "grounding": ("propose",),
                   "type_adapter": ("declaration", "encode"),
                   "interpretation_policy": ("principles",),
                   "authority": ("authorities_for",), "dependency_resolution": ("resolve",),
                   "verification_backend": ("run",), "reporter": ("render",)}
        for capability in descriptor.capabilities:
            for method in methods[capability]:
                if not callable(getattr(instance, method, None)):
                    raise ExtensionError(f"{descriptor.id} missing {method} for {capability}")
            if capability == "interpretation_policy" and not (
                    getattr(instance, "policy_id", "") and getattr(instance, "version", "")):
                raise ExtensionError("policy_id and version required")
        self._entries[descriptor.id] = (descriptor, instance)

    def get(self, extension_id: str):
        if extension_id not in self._entries:
            raise ExtensionError(f"extension not registered: {extension_id!r}")
        return self._entries[extension_id][1]

    def descriptor(self, extension_id: str) -> ExtensionDescriptor:
        if extension_id not in self._entries:
            raise ExtensionError(f"extension not registered: {extension_id!r}")
        return self._entries[extension_id][0]

    def list(self) -> list:
        return [self._entries[k][0] for k in sorted(self._entries)]

    def ids(self) -> list:
        return sorted(self._entries)


# ---------------------------------------------------------------------
# Guarded collection: extension output enters as data, never verdicts
# ---------------------------------------------------------------------

_VERDICT_WORDS = {"VERIFIED", "REFUTED", "AMBIGUOUS", "INCONSISTENT",
                  "INSUFFICIENT", "UNSUPPORTED"}


def collect_grounding_proposal(provider, source: SourceDocument) -> GroundingProposal:
    """Run a GroundingProvider and accept only a proposal."""
    out = provider.propose(source)
    if not isinstance(out, GroundingProposal):
        raise ExtensionError(
            f"grounding provider returned {type(out).__name__}, not a "
            "GroundingProposal; proposals are the only accepted output")
    return out


def collect_backend_evidence(backend, obligation: dict) -> BackendEvidence:
    """Run a VerificationBackend and accept only evidence.

    A backend that returns a verdict (a state string, or a dict with
    a state/verdict key claiming VERIFIED) is rejected here. Its
    output never reaches the trusted path as a decision.
    """
    out = backend.run(obligation)
    if isinstance(out, BackendEvidence):
        return out
    if isinstance(out, str) and out in _VERDICT_WORDS:
        raise ExtensionError(
            f"verification backend returned the verdict {out!r}; "
            "backends return evidence, the trusted verifier decides")
    if isinstance(out, dict):
        for key in ("state", "verdict", "result"):
            value = out.get(key)
            if isinstance(value, str) and value in _VERDICT_WORDS:
                raise ExtensionError(
                    f"verification backend returned a forged verdict "
                    f"under key {key!r}: {value!r}; rejected, not "
                    "relayed to the trusted path")
    raise ExtensionError(
        f"verification backend returned {type(out).__name__}, not "
        "BackendEvidence; untyped backend output is ignored by the "
        "trusted path")


__all__ = [
    "PROTOCOL_VERSION", "CAPABILITIES", "ExtensionError",
    "SourceDocument", "GroundingProposal", "AdapterDeclaration",
    "BackendEvidence", "SourceProvider", "GroundingProvider",
    "SemanticTypeAdapter", "InterpretationPolicy", "AuthorityProvider",
    "DependencyResolver", "VerificationBackend", "Reporter",
    "ExtensionDescriptor", "ExtensionRegistry",
    "collect_grounding_proposal", "collect_backend_evidence",
]
