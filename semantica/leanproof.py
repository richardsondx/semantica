"""Check a Lean correspondence theorem in a trusted consumer workspace.

The generated theorem has the declared type. Lean inspects its elaborated
target application and collects its axiom closure. Only this formal type
is certified. Proof failure is insufficient evidence, never disproof.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .workspace import _elan_bin, _exporter_env, tested_consumer_toolchains

LEANPROOF_PROTOCOL = "semantica-leanproof/2"

PERMITTED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")

_RELATIONS = {"iff": "↔", "implies": "→", "implied_by": "→"}


@dataclass
class LeanProofResult:
    """Result of a route B or C check. ``state`` is the formal
    correspondence state only; ``reasons`` always names why a
    non-verified result did not certify."""
    state: str  # VERIFIED | REFUTED | INSUFFICIENT | UNSUPPORTED
    route: str
    binding_id: str | None = None
    declaration: str | None = None
    theorem: str | None = None
    expected_statement: str | None = None
    axioms: list = field(default_factory=list)
    proof_identity: str | None = None
    toolchain: str | None = None
    scope: str = ""
    reasons: list = field(default_factory=list)
    operational_error: str | None = None

    def to_json(self) -> dict:
        return {
            "protocol": LEANPROOF_PROTOCOL,
            "state": self.state,
            "route": self.route,
            "binding_id": self.binding_id,
            "declaration": self.declaration,
            "theorem": self.theorem,
            "expected_statement": self.expected_statement,
            "axioms": list(self.axioms),
            "proof_identity": self.proof_identity,
            "toolchain": self.toolchain,
            "scope": self.scope,
            "reasons": list(self.reasons),
            "operational_error": self.operational_error,
        }

    def to_verification_result(self):
        """Wrap as a semantica.api VerificationResult with the 13
        dimensions kept separate. Only the dimensions this route
        actually establishes are marked verified."""
        from .api import DIMENSIONS, DimensionResult, VerificationResult
        dims = {name: DimensionResult(name) for name in DIMENSIONS}
        verified = self.state == "VERIFIED"
        if verified:
            dims["formal_declaration_identity"] = DimensionResult(
                "formal_declaration_identity", "verified", self.declaration)
            for name in ("formal_correspondence", "adapter_or_translation_correctness"):
                dims[name] = DimensionResult(name, "verified", self.expected_statement)
            dims["verification_freshness"] = DimensionResult(
                "verification_freshness", "verified", "checked in this invocation")
        else:
            dims["formal_correspondence"] = DimensionResult(
                "formal_correspondence",
                "operational_error" if self.operational_error else "insufficient",
                "; ".join(self.reasons))
        return VerificationResult(
            state=self.state, reasons=list(self.reasons),
            dimensions=dims, binding_id=self.binding_id)


def _proof_identity(module, theorem, statement, toolchain, axioms) -> str:
    canonical = json.dumps(
        {"module": module, "theorem": theorem, "statement": statement,
         "toolchain": toolchain, "axioms": list(axioms)},
        sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _run_checker(root: Path, module: str, source: str,
                 toolchain: str) -> tuple:
    """Elaborate ``source`` as a checker module inside the consumer
    workspace. Returns (ok, combined_output). The checker file is
    removed afterwards; it contains only the verifier's own
    expected-statement assignment and an axiom print, never a copy
    of a consumer declaration."""
    lake = _elan_bin("lake")
    if lake is None:
        return False, "no lake binary found (elan not installed)"
    env = _exporter_env(toolchain)
    build = subprocess.run([lake, "build"], cwd=root,
                           capture_output=True, text=True, timeout=900,
                           env=env)
    if build.returncode != 0:
        return False, ("consumer project build failed: " +
                       (build.stderr or build.stdout).strip()[:400])
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=root,
                                     prefix=".semantica-check-", suffix=".lean",
                                     delete=False) as tmp:
        tmp.write(source)
        checker = Path(tmp.name)
    try:
        run = subprocess.run([lake, "env", "lean", checker.name],
                             cwd=root, capture_output=True, text=True,
                             timeout=600, env=env)
    finally:
        checker.unlink(missing_ok=True)
    return run.returncode == 0, (run.stdout + run.stderr).strip()


def _parse_axioms(output: str) -> list | None:
    marker = "SEMANTICA_AXIOMS "
    rows = [line[len(marker):] for line in output.splitlines() if line.startswith(marker)]
    if len(rows) != 1:
        return None
    try:
        names = json.loads(rows[0])
    except ValueError:
        return None
    if isinstance(names, list) and all(isinstance(n, str) for n in names):
        return sorted(names)
    return None


def _operational_reason(output: str, module: str, theorem: str):
    """Classify a failed checker run as operational, or return None.

    Operational means the run failed before any semantic question
    was reached: the consumer project did not build, the binding's
    Lean module could not be imported or its object file loaded,
    or a named theorem or declaration could not be found in the
    workspace. Those failures say nothing about whether the proof
    statement holds, so they must never surface as ``REFUTED``.
    A genuine proof mismatch (the theorem was found, the expected
    statement elaborated, and the assignment failed on types)
    returns None and is reported as insufficient evidence.
    """
    low = output.lower()
    if "consumer project build failed" in output or \
            "no lake binary" in output:
        return f"operational error: {output[:300]}"
    if ("object file" in low and
            ("not found" in low or "does not exist" in low)) or \
            "unknown package" in low or "no such file" in low:
        return (f"operational error: could not load Lean module "
                f"{module} in the consumer workspace (import "
                f"failed); this is not a semantic verdict. "
                f"Lean said: {output[:300]}")
    if "unknown identifier" in low or "unknown constant" in low:
        m = re.search(r"(?i)unknown (?:identifier|constant)\W{0,4}"
                      r"([A-Za-z_][A-Za-z0-9_.]*)", output)
        name = m.group(1) if m else theorem
        return (f"operational error: declaration not found in the "
                f"consumer workspace: {name} could not be resolved; "
                f"this is not a semantic verdict. "
                f"Lean said: {output[:300]}")
    return None


def _check_theorem(root, binding, theorem: str, binder: str,
                   body: str) -> LeanProofResult:
    """The shared trusted check: build the expected statement from
    the binding, require ``theorem`` to be assignable to it, then
    apply the axiom gate."""
    route = binding.route
    result = LeanProofResult(
        state="INSUFFICIENT", route=route,
        binding_id=binding.semantic_id, declaration=binding.declaration,
        theorem=theorem, scope=binding.expected_scope)
    if binding.dependencies or binding.domain or binding.assumptions:
        result.reasons.append("unresolved dependencies or unencoded domain/assumptions")
        return result
    root = Path(root)
    if not root.exists():
        result.operational_error = f"project root does not exist: {root}"
        result.reasons.append(result.operational_error)
        return result
    if not any((root / n).exists()
               for n in ("lakefile.lean", "lakefile.toml")):
        result.operational_error = ("no Lake configuration found "
                                    "(lakefile.lean or lakefile.toml)")
        result.reasons.append(result.operational_error)
        return result
    toolchain_file = root / "lean-toolchain"
    if not toolchain_file.exists():
        result.state = "UNSUPPORTED"
        result.reasons.append("consumer project has no lean-toolchain file")
        return result
    toolchain = toolchain_file.read_text(encoding="utf-8").strip()
    result.toolchain = toolchain
    tested = tested_consumer_toolchains()
    if toolchain not in tested:
        result.state = "UNSUPPORTED"
        result.reasons.append(
            f"toolchain {toolchain!r} has no tested row in the "
            f"compatibility matrix; tested consumer toolchains: {tested}")
        return result
    statement = f"∀ ({binder}), {body}"
    result.expected_statement = statement
    encoder = (binding.adapter or {}).get("encode_declaration") if binding.route == "B" else None
    names = [binding.lean_module, theorem, binding.declaration]
    if encoder is not None:
        names.append(encoder)
    variables, sep, _ = binder.partition(":")
    if (not sep or not variables.split() or
            not all(isinstance(n, str) and re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", n)
                    for n in names) or
            not all(re.fullmatch(r"[A-Za-z]\w*", v) for v in variables.split())):
        result.reasons.append("unsupported Lean name or binder")
        return result
    relation = (binding.reference_representation.get("relation", "iff")
                if binding.route == "C" else None)
    fields = dict(MODULE=binding.lean_module, TYPE=json.dumps(statement, ensure_ascii=False),
                  TARGET=json.dumps(binding.declaration), PROOF=json.dumps(theorem),
                  ENCODER=json.dumps(encoder or ""), COUNT=str(len(variables.split())),
                  LEFT=str(relation in (None, "implied_by")).lower(),
                  RIGHT=str(relation != "implied_by").lower())
    template = Path(__file__).with_name("ProofCheck.lean.in").read_text(encoding="utf-8")
    checker = re.sub(r"@([A-Z]+)@", lambda m: fields[m[1]], template)
    try:
        ok, output = _run_checker(root, binding.lean_module, checker, toolchain)
    except (subprocess.TimeoutExpired, OSError) as exc:
        result.operational_error = str(exc)
        result.reasons.append(f"operational error: {exc}")
        return result
    if not ok:
        operational = _operational_reason(
            output, binding.lean_module, theorem)
        if operational is not None:
            result.operational_error = operational
            result.reasons.append(operational)
            return result
        result.state = "INSUFFICIENT"
        result.reasons.append(
            f"rejected: theorem {theorem} does not prove the declared "
            f"expected statement ({statement}); the claim is not "
            f"established as stated. Lean said: {output[:300]}")
        return result
    axioms = _parse_axioms(output)
    if axioms is None:
        result.reasons.append(
            f"rejected: no axiom report for {theorem} in the checker "
            "output; proof identity cannot be established")
        return result
    result.axioms = axioms
    bad = [a for a in axioms if a not in PERMITTED_AXIOMS]
    if bad:
        result.reasons.append(
            f"rejected at the axiom gate: proof of {theorem} depends "
            f"on {bad}, outside the permitted axioms "
            f"{list(PERMITTED_AXIOMS)}; 'sorryAx' in particular means "
            "the proof uses sorry and certifies nothing")
        return result
    result.proof_identity = _proof_identity(
        binding.lean_module, theorem, statement, toolchain, axioms)
    result.scope = statement
    result.state = "VERIFIED"
    result.reasons.append(
        f"theorem {theorem} proves the declared expected statement in "
        f"the consumer workspace; axioms {axioms or '[]'} are within "
        f"the permitted set; certified statement: {statement}")
    return result


def verify_route_b(project_root, binding) -> LeanProofResult:
    """Verify a route B binding: a proof-carrying type adapter
    against the ACTUAL consumer declaration named by the binding."""
    result = LeanProofResult(
        state="INSUFFICIENT", route="B",
        binding_id=getattr(binding, "semantic_id", None),
        declaration=getattr(binding, "declaration", None),
        scope=getattr(binding, "expected_scope", ""))
    adapter = getattr(binding, "adapter", None)
    if not adapter:
        result.reasons.append(
            "rejected: route B binding declares no adapter object; "
            "an adapter declaration naming what it preserves, what "
            "it omits, and its domain restriction is required")
        return result
    for key in ("adapter_id", "target_declaration",
                "preserved_proposition", "proof_theorem", "binder"):
        if not adapter.get(key):
            result.reasons.append(
                f"rejected: adapter declaration is missing {key!r}")
            return result
    if binding.adapter_id and adapter["adapter_id"] != binding.adapter_id:
        result.reasons.append(
            f"rejected: adapter object names adapter "
            f"{adapter['adapter_id']!r} but the binding's adapter_id "
            f"is {binding.adapter_id!r}")
        return result
    if adapter["target_declaration"] != binding.declaration:
        result.reasons.append(
            f"rejected: adapter is about {adapter['target_declaration']!r}, "
            f"not the binding's actual declaration {binding.declaration!r}; "
            "a proof about an unrelated wrapper declaration does not "
            "certify the declaration itself")
        return result
    checked = _check_theorem(
        project_root, binding, adapter["proof_theorem"],
        adapter["binder"], f"({adapter['preserved_proposition']})")
    if checked.state == "VERIFIED":
        checked.reasons.append(
            "only the preserved property in the Lean statement was proved. "
            "Prose descriptions, restrictions and omitted fields are not certified.")
    return checked


def verify_route_c(project_root, binding) -> LeanProofResult:
    """Verify a route C binding: a native Lean theorem whose
    statement must match the expected shape built from the binding's
    declared reference representation and target declaration."""
    result = LeanProofResult(
        state="INSUFFICIENT", route="C",
        binding_id=getattr(binding, "semantic_id", None),
        declaration=getattr(binding, "declaration", None),
        theorem=getattr(binding, "native_theorem", None),
        scope=getattr(binding, "expected_scope", ""))
    ref = getattr(binding, "reference_representation", None)
    if not isinstance(ref, dict):
        result.reasons.append(
            "rejected: route C binding must declare its reference "
            "representation as an object with binder, proposition, "
            "target, and relation; without a declared reference the "
            "expected theorem statement cannot be constructed")
        return result
    for key in ("binder", "proposition", "target"):
        if not isinstance(ref.get(key), str) or not ref[key]:
            result.reasons.append(
                f"rejected: reference representation is missing {key!r}")
            return result
    relation = ref.get("relation", "iff")
    if not isinstance(relation, str) or relation not in _RELATIONS:
        result.reasons.append(
            f"rejected: relation {relation!r} is not one of "
            f"{sorted(_RELATIONS)}")
        return result
    if not re.search(r"(?<![\w.])" + re.escape(binding.declaration) + r"(?![\w.])", ref["target"]):
        result.reasons.append(
            f"rejected: reference target {ref['target']!r} does not "
            f"mention the binding's actual declaration "
            f"{binding.declaration!r}; a theorem about another "
            "proposition does not certify this declaration")
        return result
    if not binding.native_theorem:
        result.reasons.append(
            "rejected: route C binding names no native_theorem")
        return result
    lhs, rhs = ref["proposition"], ref["target"]
    if relation == "implied_by":
        lhs, rhs = rhs, lhs
    body = f"({lhs}) {_RELATIONS[relation]} ({rhs})"
    return _check_theorem(project_root, binding, binding.native_theorem,
                          ref["binder"], body)


__all__ = [
    "LEANPROOF_PROTOCOL", "PERMITTED_AXIOMS", "LeanProofResult",
    "verify_route_b", "verify_route_c",
]
