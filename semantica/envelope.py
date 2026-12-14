"""Evidence records. Digest integrity, text replay and Lean replay are distinct.

Never infer a workspace result from an envelope or a text certificate.
"""
from __future__ import annotations

import hashlib
import json

from .certificate import certificate_id
from .kernel import sha256_text

ENVELOPE_SCHEMA = "semantica-certificate-envelope/2"

# The freshness inputs an envelope pins. Changing any one of these
# makes the envelope stale; anything else does not.
FRESHNESS_INPUTS = (
    "source_sha256",
    "interpretation_sha256",
    "declaration_fingerprint",
    "toolchain",
    "binding_sha256",
)


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def _envelope_id(envelope: dict) -> str:
    core = {k: v for k, v in envelope.items() if k != "envelope_id"}
    return hashlib.sha256(_canonical(core).encode("utf-8")).hexdigest()


def certificate_hash(cert: dict | None) -> str | None:
    """Content hash of an existing certificate, by its own id
    scheme (semantica.certificate.certificate_id)."""
    if cert is None:
        return None
    return certificate_id(cert)


def build_envelope(result, *, binding_id=None, declaration=None,
                   module=None, toolchain=None, scope="",
                   assumptions=None, source_text=None,
                   interpretation_repr=None,
                   declaration_fingerprint=None,
                   workspace_revision=None, proof=None, binding=None) -> dict:
    """Export a VerificationResult (semantica.api) as an envelope.

    ``interpretation_repr`` is the declared reference representation
    (text or SIR JSON); its hash pins the interpretation as a
    freshness input. Nothing in the envelope re-decides the result:
    ``state`` and ``dimensions`` are copied from the trusted result.
    """
    dims = {}
    for name, dim in (getattr(result, "dimensions", None) or {}).items():
        dims[name] = dim.to_json() if hasattr(dim, "to_json") else dict(dim)
    cert = getattr(result, "certificate", None)
    freshness = {
        "source_sha256": sha256_text(source_text)
        if source_text is not None else None,
        "interpretation_sha256": sha256_text(
            interpretation_repr if isinstance(interpretation_repr, str)
            else _canonical(interpretation_repr))
        if interpretation_repr is not None else None,
        "declaration_fingerprint": declaration_fingerprint,
        "toolchain": toolchain,
    }
    envelope = {
        "schema": ENVELOPE_SCHEMA,
        "state": result.state,
        "reasons": list(getattr(result, "reasons", []) or []),
        "counterexample": getattr(result, "counterexample", None),
        "binding_id": binding_id if binding_id is not None
        else getattr(result, "binding_id", None),
        "declaration": declaration,
        "module": module,
        "toolchain": toolchain,
        "workspace_revision": workspace_revision,
        "assumptions": list(assumptions or []),
        "scope": scope,
        "certificate_hash": certificate_hash(cert),
        "certificate_id": (cert or {}).get("certificate_id"),
        "dimensions": dims,
        "freshness_inputs": freshness,
    }
    if proof is not None:
        envelope["proof"] = proof
        envelope["binding"] = binding
        freshness["binding_sha256"] = sha256_text(_canonical(binding))
    envelope["envelope_id"] = _envelope_id(envelope)
    return envelope


def check_freshness(envelope: dict, current: dict) -> dict:
    """Pure staleness check. ``current`` maps freshness-input names
    to their current values; only names present in ``current`` are
    compared. Returns {"status": "fresh"|"stale", "changed": [...]}
    with every changed input named."""
    pinned = envelope.get("freshness_inputs") or {}
    changed = [name for name in FRESHNESS_INPUTS
               if name in current and pinned.get(name) != current[name]]
    return {"status": "stale" if changed else "fresh",
            "changed": changed}


def check_integrity(envelope: dict, *, certificate: dict | None = None,
                    source_text: str | None = None,
                    current: dict | None = None) -> tuple:
    """Replay an envelope. Returns (ok, problems).

    Fails when: the envelope schema is wrong, the envelope id does
    not match its contents (tampered), a supplied certificate's
    hash does not match the referenced hash, or a supplied source
    text does not match the recorded source hash. When ``current``
    freshness inputs are supplied and any has changed, the result
    is not ok and the problem names the stale input.
    """
    problems: list = []
    if not isinstance(envelope, dict) or \
            envelope.get("schema") != ENVELOPE_SCHEMA:
        return False, [f"envelope schema is not {ENVELOPE_SCHEMA}"]
    if not isinstance(envelope.get("freshness_inputs"), dict):
        return False, ["malformed freshness inputs"]
    if certificate is not None and not isinstance(certificate, dict):
        return False, ["malformed certificate"]
    if envelope.get("envelope_id") != _envelope_id(envelope):
        problems.append("envelope_id does not match envelope contents "
                        "(envelope was tampered with)")
    if certificate is not None:
        if envelope.get("certificate_hash") is None:
            problems.append("envelope references no certificate but "
                            "one was supplied")
        elif certificate_hash(certificate) != \
                envelope["certificate_hash"]:
            problems.append("certificate hash does not match the "
                            "envelope's referenced certificate_hash "
                            "(certificate was tampered with)")
    if source_text is not None:
        pinned = (envelope.get("freshness_inputs") or {}).get(
            "source_sha256")
        if sha256_text(source_text) != pinned:
            problems.append("source text does not match the recorded "
                            "source_sha256 (source changed; envelope "
                            "is stale)")
    if current is not None:
        freshness = check_freshness(envelope, current)
        if freshness["status"] == "stale":
            problems.append("stale input(s): " +
                            ", ".join(freshness["changed"]))
    return (not problems), problems


def replay_envelope(envelope: dict, *, certificate=None, source_text=None, current=None):
    """Replay a standard certificate. For Lean proofs use project.replay_binding."""
    from .certificate import verify_certificate
    ok, problems = check_integrity(envelope, certificate=certificate,
                                   source_text=source_text, current=current)
    if not ok:
        return False, problems
    if certificate is None or "proof" in envelope:
        return False, ["missing certificate or Lean proof requires explicit workspace replay"]
    ok, problems = verify_certificate(certificate, source_text=source_text)
    if not ok:
        return False, problems
    # Reject even a rehashed envelope that adds an unrelated Lean subject,
    # review status or wider scope to a real text certificate.
    from .api import _result_from_certificate
    try:
        result = _result_from_certificate(certificate)
    except (ValueError, KeyError, TypeError):
        return False, ["unsupported text certificate shape"]
    expected = build_envelope(result, source_text=certificate["source"]["text"])
    plain = build_envelope(result)
    if envelope != expected and envelope != plain:
        return False, ["envelope contains claims outside the replayed text certificate"]
    return True, []


__all__ = [
    "check_integrity",
    "ENVELOPE_SCHEMA", "FRESHNESS_INPUTS", "build_envelope",
    "certificate_hash", "check_freshness", "replay_envelope",
]
