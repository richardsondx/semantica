"""Public Semantica SDK.

This is the stable public surface for external projects. It wraps the
existing trusted kernel (``semantica.kernel``) and certificate code
(``semantica.certificate``) only. No code in this package decides a
verdict on its own, and no extension can decide one through it: a
verification result is produced exclusively by re-running the trusted
kernel / certificate path over the declared inputs.

Results keep the 13 verification dimensions from ARCHITECTURE_SPEC.md
separate. A result carries the kernel state (VERIFIED, REFUTED,
AMBIGUOUS, INCONSISTENT, INSUFFICIENT, UNSUPPORTED) as one dimension
(formal correspondence), never as a single unconditional label that
hides the other twelve.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..certificate import build_certificate, verify_certificate
from ..grounding import Interpretation, interpret_source
from ..kernel import KernelResult, check_ambiguity, check_equivalence, validate_spans, sha256_text
from ..parser import parse_model_text
from ..sir import Domain, Expr

SDK_PROTOCOL_VERSION = "semantica-sdk/1"

# The 13 independent verification dimensions, in spec order.
DIMENSIONS = (
    "source_integrity",
    "source_evidence_integrity",
    "interpretation_provenance",
    "declared_source_coverage",
    "formal_declaration_identity",
    "adapter_or_translation_correctness",
    "formal_correspondence",
    "domain_restrictions_and_assumptions",
    "non_vacuity",
    "dependency_closure",
    "competing_interpretation_status",
    "independent_review_status",
    "verification_freshness",
)

# Dimension statuses are not verdicts. ``not_checked`` is the honest
# default for any dimension this SDK path did not actually establish.
DIMENSION_STATUSES = (
    "verified", "refuted", "not_checked", "stale",
    "operational_error", "insufficient", "unsupported",
)


@dataclass
class DimensionResult:
    """One verification dimension, reported on its own."""
    name: str
    status: str = "not_checked"
    detail: str = ""

    def __post_init__(self):
        if self.name not in DIMENSIONS:
            raise ValueError(f"unknown verification dimension: {self.name!r}")
        if self.status not in DIMENSION_STATUSES:
            raise ValueError(f"unknown dimension status: {self.status!r}")

    def to_json(self) -> dict:
        return {"name": self.name, "status": self.status, "detail": self.detail}


@dataclass
class VerificationResult:
    """Typed result of a trusted verification run.

    ``state`` is the kernel state for the formal-correspondence
    dimension only. The full picture is ``dimensions``: callers must
    not treat ``state == "VERIFIED"`` as a claim about source
    integrity, coverage, review, or any other dimension.
    """
    state: str
    reasons: list = field(default_factory=list)
    counterexample: dict | None = None
    worlds_checked: int = 0
    admissible_worlds: int = 0
    dimensions: dict = field(default_factory=dict)  # name -> DimensionResult
    certificate: dict | None = None
    binding_id: str | None = None

    def dimension(self, name: str) -> DimensionResult:
        return self.dimensions.get(name, DimensionResult(name))

    def to_json(self) -> dict:
        return {
            "protocol": SDK_PROTOCOL_VERSION,
            "state": self.state,
            "reasons": list(self.reasons),
            "counterexample": self.counterexample,
            "worlds_checked": self.worlds_checked,
            "admissible_worlds": self.admissible_worlds,
            "dimensions": {name: self.dimensions[name].to_json()
                           for name in DIMENSIONS if name in self.dimensions},
            "certificate_id": (self.certificate or {}).get("certificate_id"),
            "binding_id": self.binding_id,
        }


def _dimensions_for(kernel_result: KernelResult, *,
                    source_text: str | None = None,
                    spans: list | None = None,
                    interpretation: Interpretation | None = None,
                    declaration: str | None = None,
                    adapter_id: str | None = None,
                    has_competing: bool = False) -> dict:
    dims = {name: DimensionResult(name) for name in DIMENSIONS}
    state = kernel_result.state
    # 7. Formal correspondence is exactly what the kernel decided.
    dims["formal_correspondence"] = DimensionResult(
        "formal_correspondence",
        "verified" if state == "VERIFIED" else
        "refuted" if state in ("REFUTED", "AMBIGUOUS") else
        "insufficient" if state == "INSUFFICIENT" else
        "unsupported" if state == "UNSUPPORTED" else
        "refuted" if state == "INCONSISTENT" else "not_checked",
        "; ".join(kernel_result.reasons))
    # 9. Non-vacuity: INCONSISTENT means the assumptions admit no world.
    if state == "INCONSISTENT":
        dims["non_vacuity"] = DimensionResult(
            "non_vacuity", "refuted",
            "declared assumptions admit no admissible world")
    elif kernel_result.admissible_worlds > 0:
        dims["non_vacuity"] = DimensionResult(
            "non_vacuity", "verified",
            f"{kernel_result.admissible_worlds} admissible world(s)")
    # 2 + 4. Evidence spans, when a source was supplied.
    if source_text is not None:
        if spans:
            problems = validate_spans(source_text, spans)
            dims["source_evidence_integrity"] = DimensionResult(
                "source_evidence_integrity",
                "refuted" if problems else "verified",
                "; ".join(problems) if problems else "all spans match the source")
            dims["declared_source_coverage"] = DimensionResult(
                "declared_source_coverage", "verified",
                f"{len(spans)} evidence span(s) declared; coverage is "
                "limited to those spans")
        else:
            dims["source_evidence_integrity"] = DimensionResult(
                "source_evidence_integrity", "insufficient",
                "no evidence spans declared")
        dims["source_integrity"] = DimensionResult(
            "source_integrity", "verified",
            f"source sha256 {sha256_text(source_text)}")
    # 3. Interpretation provenance: the grounding rules actually used.
    if interpretation is not None:
        rules = list(getattr(interpretation, "rules_used", []) or [])
        dims["interpretation_provenance"] = DimensionResult(
            "interpretation_provenance",
            "verified" if rules else "not_checked",
            f"grounding rules: {rules}" if rules else "no grounding rules recorded")
    # 5. Declaration identity: only when a binding names one.
    if declaration:
        dims["formal_declaration_identity"] = DimensionResult(
            "formal_declaration_identity", "not_checked",
            f"declaration named by binding: {declaration} "
            "(text verification does not resolve a Lean declaration)")
    # 6. Adapter correctness: only when an adapter was declared.
    if adapter_id:
        dims["adapter_or_translation_correctness"] = DimensionResult(
            "adapter_or_translation_correctness", "not_checked",
            f"adapter {adapter_id} declared; its preservation proof is "
            "not checked by this route")
    if state in ("VERIFIED", "REFUTED", "AMBIGUOUS"):
        dims["domain_restrictions_and_assumptions"] = DimensionResult(
            "domain_restrictions_and_assumptions", "verified",
            "kernel checked the declared domain and assumptions only")
    # 11. Competing interpretations.
    if has_competing and state in ("VERIFIED", "REFUTED", "AMBIGUOUS"):
        dims["competing_interpretation_status"] = DimensionResult(
            "competing_interpretation_status",
            "refuted" if state == "AMBIGUOUS" else "verified",
            "competing interpretations were checked by the kernel")
    # 13. Freshness: this result was computed in this call.
    dims["verification_freshness"] = DimensionResult(
        "verification_freshness", "verified",
        "computed by the trusted kernel in this call")
    # 10 dependency closure and 12 independent review stay not_checked:
    # nothing in this path establishes them, and the SDK says so.
    return dims


@dataclass
class SemanticProject:
    """An external project consuming Semantica through the public SDK."""
    root: Path

    @classmethod
    def open(cls, root) -> "SemanticProject":
        path = Path(root)
        if not path.exists():
            raise FileNotFoundError(f"project root does not exist: {path}")
        return cls(root=path)

    # -- discovery ------------------------------------------------------
    def list_bindings(self) -> list:
        """Bindings registered for this project, via the binding
        protocol (semantica.binding). Returns [] when the project has
        no binding manifest yet. Never guesses declarations."""
        from ..project import discover_bindings
        return discover_bindings(self.root)

    def check_binding(self, semantic_id, *, trusted_dependencies=None):
        """Issue a project envelope using optional caller-selected proof pins."""
        from ..project import _evaluate
        binding, = [b for b in self.list_bindings() if b.semantic_id == semantic_id]
        return _evaluate(self.root, binding, trusted_dependencies)

    def replay_binding(self, envelope, *, trusted_dependencies=None):
        """Run Lake in this trusted project and compare the entire regenerated record."""
        from ..project import replay_binding
        return replay_binding(self.root, envelope, trusted_dependencies=trusted_dependencies)

    def list_dimension_names(self) -> list:
        return list(DIMENSIONS)

    # -- interpretation ---------------------------------------------------
    def interpret(self, source_text: str) -> Interpretation:
        """Ground a source text with the existing grounding rules.
        Raises UnsupportedSource for text outside the fragment."""
        return interpret_source(source_text)

    # -- trusted verification ---------------------------------------------
    def verify(self, source_text: str, candidate_text: str, *,
               assumptions: list | None = None,
               extra_interpretations: list | None = None,
               binding=None, backend: str = "exhaustive") -> VerificationResult:
        """Verify a candidate formalization against a source text.

        The verdict comes only from build_certificate, which runs the
        trusted kernel. Extensions are never consulted for a verdict.
        ``binding`` (a semantica.binding.Binding) may name the Lean
        declaration and adapter this check is about; it registers
        identity, it does not change the verdict.
        """
        try:
            interpretation = interpret_source(source_text)
            candidate = parse_model_text(candidate_text)
            extras = [parse_model_text(t) for t in (extra_interpretations or [])]
        except ValueError as exc:
            return self._refusal("UNSUPPORTED", str(exc))
        cert = build_certificate(
            source_text, interpretation, candidate, candidate_text,
            assumptions=assumptions or [],
            extra_interpretations=extras or None,
            backend=backend)
        return _result_from_certificate(cert, binding=binding, interpretation=interpretation)

    @staticmethod
    def _refusal(state, detail):
        return VerificationResult(state=state, reasons=[detail],
                                  dimensions={k: DimensionResult(k) for k in DIMENSIONS})

    def verify_with_providers(self, registry, *, source_provider: str,
                              grounding_provider: str, source_id: str, revision: str,
                              sha256: str, candidate: Expr, domain: Domain) -> VerificationResult:
        """Check a provider's explicit SIR reading against an independently pinned text.

        Provider premises remain trusted inputs. No evidence supplied by a
        plugin can substitute for running the finite checker.
        """
        from ..extensions import SourceDocument, collect_grounding_proposal
        for name, role in ((source_provider, "source"), (grounding_provider, "grounding")):
            if role not in registry.descriptor(name).capabilities:
                return self._refusal("UNSUPPORTED", f"{name} does not declare {role}")
        doc = registry.get(source_provider).fetch(source_id, revision)
        if (not isinstance(doc, SourceDocument) or doc.source_id != source_id or
                doc.revision != revision or doc.sha256 != sha256 or not doc.text or
                sha256_text(doc.text) != sha256):
            return self._refusal("INSUFFICIENT", "source identity or digest mismatch")
        proposal = collect_grounding_proposal(registry.get(grounding_provider), doc)
        if proposal.unresolved or proposal.expr is None:
            return self._refusal("INSUFFICIENT", "missing or unresolved interpretation")
        spans = []
        for span in proposal.evidence_spans:
            if isinstance(span, str) and span == doc.text:
                span = {"start": 0, "end": len(doc.text), "text": doc.text}
            if not isinstance(span, dict) or not span.get("text"):
                return self._refusal("INSUFFICIENT", "expected nonempty evidence spans")
            spans.append(span)
        return self.verify_expressions(proposal.expr, candidate, domain,
                                       assumptions=proposal.assumptions,
                                       source_text=doc.text, spans=spans)

    def verify_expressions(self, reference: Expr, candidate: Expr,
                           domain: Domain, *,
                           assumptions: list | None = None,
                           source_text: str | None = None,
                           spans: list | None = None) -> VerificationResult:
        """Verify two SIR expressions directly through the trusted
        kernel (check_equivalence). No certificate is issued."""
        result = check_equivalence(reference, candidate, domain,
                                   assumptions=assumptions or [],
                                   source_text=source_text, spans=spans)
        dims = _dimensions_for(result, source_text=source_text, spans=spans)
        return VerificationResult(
            state=result.state, reasons=list(result.reasons),
            counterexample=result.counterexample,
            worlds_checked=result.worlds_checked,
            admissible_worlds=result.admissible_worlds, dimensions=dims)

    def check_competing(self, interpretations: list, domain: Domain, *,
                        assumptions: list | None = None) -> VerificationResult | None:
        """Check declared competing interpretations for ambiguity
        through the trusted kernel. None means they all agree."""
        result = check_ambiguity(interpretations, domain, assumptions or [])
        if result is None:
            return None
        dims = _dimensions_for(result, has_competing=True)
        return VerificationResult(
            state=result.state, reasons=list(result.reasons),
            counterexample=result.counterexample,
            worlds_checked=result.worlds_checked,
            admissible_worlds=result.admissible_worlds, dimensions=dims)

    def replay_certificate(self, cert: dict, *,
                           source_text: str | None = None) -> tuple:
        """Independently replay a certificate through the existing
        verifier. Returns (ok, problems). Trusts nothing in the cert."""
        return verify_certificate(cert, source_text=source_text)

    # -- certificate envelope (Phase 3) --------------------------------
    def export_envelope(self, result: VerificationResult, **kw) -> dict:
        """Export a verification result as a versioned certificate
        envelope (semantica-certificate-envelope/1). See
        semantica.envelope. The envelope references the existing
        certificate by hash; it does not replace it."""
        from ..envelope import build_envelope
        return build_envelope(result, **kw)

    def replay_envelope(self, envelope: dict, **kw) -> tuple:
        """Replay a plain text certificate envelope. Use replay_binding for Lean."""
        from ..envelope import replay_envelope
        return replay_envelope(envelope, **kw)

    def check_envelope_freshness(self, envelope: dict,
                                 current: dict) -> dict:
        """Pure staleness check for an envelope against current
        input hashes. Returns {"status", "changed"} with each
        changed input named."""
        from ..envelope import check_freshness
        return check_freshness(envelope, current)

    def verify_binding(self, binding, source_text: str,
                       candidate_text: str, **kw) -> VerificationResult:
        """Compare supplied text only. The binding is an unchecked annotation."""
        return self.verify(source_text, candidate_text, binding=binding, **kw)


def _result_from_certificate(cert, *, binding=None, interpretation=None):
    """Project a freshly checked text certificate onto SDK dimensions."""
    source_text = cert["source"]["text"]
    if interpretation is None:
        interpretation = interpret_source(source_text)
    result = cert["result"]
    kernel_result = KernelResult(
        result["state"], list(result["reasons"]),
        counterexample=result.get("counterexample"),
        worlds_checked=result.get("worlds_checked", 0),
        admissible_worlds=result.get("admissible_worlds", 0))
    dims = _dimensions_for(
        kernel_result, source_text=source_text, spans=interpretation.spans,
        interpretation=interpretation,
        declaration=getattr(binding, "declaration", None),
        adapter_id=getattr(binding, "adapter_id", None),
        has_competing=bool(cert.get("extra_interpretations")))
    return VerificationResult(
        state=result["state"], reasons=list(result["reasons"]),
        counterexample=result.get("counterexample"),
        worlds_checked=result.get("worlds_checked", 0),
        admissible_worlds=result.get("admissible_worlds", 0),
        dimensions=dims, certificate=cert,
        binding_id=getattr(binding, "semantic_id", None))


def result_to_json(result: VerificationResult) -> str:
    return json.dumps(result.to_json(), indent=2, ensure_ascii=False)


__all__ = [
    "SDK_PROTOCOL_VERSION", "DIMENSIONS", "DIMENSION_STATUSES",
    "DimensionResult", "VerificationResult", "SemanticProject",
    "result_to_json",
]
