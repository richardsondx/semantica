"""Proof-carrying certificates for the Lean bridge path.

A Lean certificate (version lean-certificate/1) records the full
claim behind a bridge verdict: the source text hash, the module
hash, the named declaration, the elaborated declaration
fingerprint, the transitive dependency fingerprints, the Lean
version, the parameters and their types, the typed SIR for the
candidate and the reference, the grounded reference and its
domain, the proof script, the proof's axiom report, the
verification scope, and the trusted premises that remain.

The fingerprint of a declaration is the SHA-256 hash of the
text Lean's `#print` produces for it. The exporter reports the
printed text; this module hashes it. The independent verifier
(tools/verify_lean_certificate.py) recomputes every field from
the source text and the module file and rejects any mismatch.
It never executes text stored in the certificate: it regenerates
the proof script from the recorded SIR and compiles only its own
regeneration.
"""
import hashlib
import json

from .sir_lean import transcribe

VERSION = "lean-certificate/1"
SCOPE_UNIVERSAL = "universal-lean-checked"

TRUSTED_PREMISES = [
    "The Lean kernel (the pinned Lean toolchain) checks the proof "
    "terms. A proof the kernel accepts is the ground for the "
    "equivalence claim.",
    "The grounding of the source text (semantica.grounding) is "
    "shared by the bridge and the verifier. The reference it "
    "produces is the declared interpretation of the source text.",
    "The transcription from SIR JSON to typed SIR follows the "
    "rules stated in semantica/sir_lean.py. The bridge and the "
    "independent verifier implement the rules separately and "
    "compare results, so a single implementation error shows as "
    "a mismatch.",
    "Declaration fingerprints are hashes of Lean `#print` output. "
    "A collision in SHA-256 would hide a changed declaration.",
    "Compiling a Lean module executes Lean code. Certificates "
    "are verified against modules the caller supplies and "
    "trusts, in a fresh temporary directory.",
]


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(core):
    return json.dumps(core, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def certificate_id(cert):
    core = {k: v for k, v in cert.items() if k != "certificate_id"}
    return _sha(_canonical(core))


def build_lean_certificate(*, state, source_text, module_bytes, symbol,
                           payload, toolchain, interp, candidate, kernel_cert,
                           proof_script, proof_axioms):
    """Assemble a Lean certificate from a completed bridge check.

    `payload` is the exporter payload for the declaration (its
    printed form, dependency prints, parameters, and axioms).
    `candidate` is the unwrapped candidate Expr. `interp` is the
    grounded interpretation of the source text.
    """
    kinds = {p["name"]: p["kind"] for p in payload["params"]}
    cand_text, cand_typed = transcribe(candidate.to_json(), kinds)
    ref_text, ref_typed = (None, None)
    if state == "VERIFIED":
        ref_text, ref_typed = transcribe(interp.expr.to_json(), kinds)
    dependencies = [
        {"name": name, "fingerprint": _sha(text)}
        for name, text in sorted(payload["dependency_prints"].items())
    ]
    cert = {
        "version": VERSION,
        "state": state,
        "verification_scope": SCOPE_UNIVERSAL,
        "source_sha256": _sha(source_text),
        "module_sha256": hashlib.sha256(module_bytes).hexdigest(),
        "module_name": "Subject",
        "symbol": symbol,
        "decl_fingerprint": _sha(payload["decl_print"]),
        "dependencies": dependencies,
        "dependencies_sha256": _sha(_canonical(dependencies)),
        "lean_version": payload["lean_version"],
        "toolchain": toolchain,
        "params": payload["params"],
        "declaration_axioms": payload["axioms"],
        "domain": interp.domain.to_json(),
        "assumptions": kernel_cert["assumptions"],
        "modality": interp.modality,
        "candidate_sir": candidate.to_json(),
        "reference_sir": interp.expr.to_json(),
        "typed_sir": {"candidate": cand_typed, "reference": ref_typed},
        "lean_data": {"candidate": cand_text, "reference": ref_text},
        "proof_script": proof_script,
        "proof_axioms": proof_axioms,
        "kernel_certificate_id": kernel_cert["certificate_id"],
        "trusted_premises": list(TRUSTED_PREMISES),
    }
    cert["certificate_id"] = certificate_id(cert)
    return cert


def check_lean_certificate_consistency(cert, *, source_text, module_bytes,
                                       kernel_cert):
    """Internal consistency of a Lean certificate against the
    source text, the module bytes, and the kernel certificate it
    rides on. This checks hashes and re-derives the typed SIR.
    The independent verifier performs these checks and the full
    proof replay as well. Returns (ok, errors)."""
    errors = []
    if cert.get("version") != VERSION:
        errors.append(f"unknown Lean certificate version: {cert.get('version')}")
    if cert.get("certificate_id") != certificate_id(cert):
        errors.append("certificate_id does not match certificate contents")
    if cert.get("source_sha256") != _sha(source_text):
        errors.append("source hash mismatch")
    if cert.get("module_sha256") != hashlib.sha256(module_bytes).hexdigest():
        errors.append("module hash mismatch")
    if cert.get("kernel_certificate_id") != kernel_cert["certificate_id"]:
        errors.append("kernel certificate link mismatch")
    if cert.get("verification_scope") != SCOPE_UNIVERSAL:
        errors.append("verification scope is not the universal Lean scope")
    if cert.get("assumptions") != kernel_cert["assumptions"]:
        errors.append("assumptions do not match the kernel certificate")
    kinds = {p["name"]: p["kind"] for p in cert.get("params", [])}
    try:
        cand_text, cand_typed = transcribe(cert["candidate_sir"], kinds)
        if cand_text != cert["lean_data"]["candidate"]:
            errors.append("candidate Lean data does not match its SIR")
        if cand_typed != cert["typed_sir"]["candidate"]:
            errors.append("candidate typed SIR does not match its SIR")
        if cert.get("state") == "VERIFIED":
            ref_text, ref_typed = transcribe(cert["reference_sir"], kinds)
            if ref_text != cert["lean_data"]["reference"]:
                errors.append("reference Lean data does not match its SIR")
            if ref_typed != cert["typed_sir"]["reference"]:
                errors.append("reference typed SIR does not match its SIR")
    except (ValueError, KeyError, TypeError) as exc:
        errors.append(f"typed SIR re-derivation failed: {exc}")
    deps = cert.get("dependencies", [])
    if cert.get("dependencies_sha256") != _sha(_canonical(deps)):
        errors.append("dependency fingerprint list hash mismatch")
    return (not errors), errors
