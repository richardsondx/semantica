"""Routes B and C: verified Lean proof routes (Phase 4).

Both routes are checked inside the CONSUMER's own Lake workspace,
the same way :mod:`semantica.workspace` resolves declarations: the
project is built with its own lakefile and toolchain, and a small
checker module is elaborated with ``lake env lean`` in that
workspace. Nothing is copied into a standalone project and no
different toolchain is substituted.

The verifier, not the consumer, constructs the expected statement:

- Route B (proof-carrying type adapter): the binding's ``adapter``
  declaration names the adapter, the consumer declaration it adapts,
  what the encoding preserves, what it omits, and its domain
  restriction. The expected statement is the adapter's declared
  ``preserved_proposition`` under its declared ``binder``. The
  adapter's ``proof_theorem`` must be assignable to exactly that
  statement, and the statement must be about the binding's actual
  declaration: an adapter whose ``target_declaration`` names a
  different (wrapper) declaration is rejected before Lean runs.
  Only the preserved property is certified, at the binding's
  declared scope; omitted information is recorded, never certified.
- Route C (native Lean semantic proof): the binding's
  ``reference_representation`` declares ``binder``, ``proposition``
  (the reference interpretation, as a Lean proposition over the
  binder), ``target`` (the target declaration applied to the
  binder), and ``relation`` (``iff``, ``implies``, or
  ``implied_by``). The expected statement is
  ``forall (binder), proposition <relation> target``. The binding's
  ``native_theorem`` must be assignable to exactly that statement.
  A theorem proving ``True`` or an unrelated proposition cannot be
  assigned to it and is rejected with the Lean error named.

Both routes then apply the axiom gate: ``#print axioms`` for the
proof theorem must list only the permitted axioms (``propext``,
``Classical.choice``, ``Quot.sound``). ``sorryAx`` or any custom
axiom rejects the proof, however correct its statement is.

Outcomes are kept honest: ``VERIFIED`` means the expected statement
was elaborated in the consumer workspace and the axiom gate passed.
A proof that does not establish the declared statement is
``REFUTED`` (route B: the claimed preservation does not hold as
stated) or reported as a rejection with the named reason in
``reasons``. An axiom-gate failure is ``INSUFFICIENT``: the evidence
does not establish the claim. An operational failure (no Lake
project, build failure, a module that cannot be imported or
loaded, a theorem or declaration that cannot be found) is never a
verdict: it sets ``operational_error`` and leaves the state
``INSUFFICIENT``, the same classification the workspace bridge
makes for the identical input. Only a failure to prove the
expected statement about declarations that were actually found
and elaborated is ``REFUTED``.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .workspace import _elan_bin, _exporter_env, tested_consumer_toolchains

LEANPROOF_PROTOCOL = "semantica-leanproof/1"

PERMITTED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")

_RELATIONS = {"iff": "↔", "implies": "→", "implied_by": "←"}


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
        dims["formal_declaration_identity"] = DimensionResult(
            "formal_declaration_identity",
            "verified" if not self.operational_error else "operational_error",
            f"declaration {self.declaration} in the consumer workspace"
            if not self.operational_error else self.operational_error)
        dims["adapter_or_translation_correctness"] = DimensionResult(
            "adapter_or_translation_correctness",
            "verified" if verified else
            "refuted" if self.state == "REFUTED" else "insufficient",
            "; ".join(self.reasons))
        dims["formal_correspondence"] = DimensionResult(
            "formal_correspondence",
            "verified" if verified else
            "refuted" if self.state == "REFUTED" else "insufficient",
            f"expected statement checked in the consumer workspace: "
            f"{self.expected_statement}")
        dims["domain_restrictions_and_assumptions"] = DimensionResult(
            "domain_restrictions_and_assumptions",
            "verified" if verified else "not_checked",
            f"certified scope only: {self.scope}" if self.scope else
            "no scope declared")
        dims["verification_freshness"] = DimensionResult(
            "verification_freshness", "verified",
            "computed by the Lean proof checker in this call")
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
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
    checker = root / f".semantica-check-{digest}.lean"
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
    checker.write_text(source, encoding="utf-8")
    try:
        run = subprocess.run([lake, "env", "lean", checker.name],
                             cwd=root, capture_output=True, text=True,
                             timeout=600, env=env)
    finally:
        checker.unlink(missing_ok=True)
    return run.returncode == 0, (run.stdout + run.stderr).strip()


def _parse_axioms(output: str, theorem: str) -> list | None:
    """Axioms named by `#print axioms <theorem>` in checker output.
    None when no axiom report for the theorem was found."""
    for line in output.splitlines():
        if "does not depend on any axioms" in line and \
                theorem.split(".")[-1] in line:
            return []
        m = re.search(r"depends on axioms:\s*\[([^\]]*)\]", line)
        if m:
            return [a.strip() for a in m.group(1).split(",") if a.strip()]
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
    returns None here and stays ``REFUTED`` in the caller.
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
        m = re.search(r"unknown (?:identifier|constant)\W{0,4}"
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
    checker = (f"import {binding.lean_module}\n\n"
               f"theorem _semantica_expected : {statement} := {theorem}\n\n"
               f"#print axioms {theorem}\n")
    ok, output = _run_checker(root, binding.lean_module, checker, toolchain)
    if not ok:
        operational = _operational_reason(
            output, binding.lean_module, theorem)
        if operational is not None:
            result.operational_error = operational
            result.reasons.append(operational)
            return result
        result.state = "REFUTED"
        result.reasons.append(
            f"rejected: theorem {theorem} does not prove the declared "
            f"expected statement ({statement}); the claim is not "
            f"established as stated. Lean said: {output[:300]}")
        return result
    axioms = _parse_axioms(output, theorem)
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
    result.state = "VERIFIED"
    result.reasons.append(
        f"theorem {theorem} proves the declared expected statement in "
        f"the consumer workspace; axioms {axioms or '[]'} are within "
        f"the permitted set; certified scope: {binding.expected_scope}")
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
    if checked.state == "REFUTED":
        checked.reasons = [
            f"REFUTED: the adapter's claimed preservation is false as "
            f"stated: proof theorem {adapter['proof_theorem']} does "
            f"not prove the declared preserved property "
            f"({adapter['preserved_proposition']}) for the actual "
            f"declaration {binding.declaration}; the preserved "
            f"property and the actual declaration disagree. "
            f"Original checker reason: "
            + checked.reasons[0]] if checked.reasons else checked.reasons
    if checked.state == "VERIFIED":
        omitted = adapter.get("omits") or []
        checked.reasons.append(
            f"adapter {adapter['adapter_id']} certifies only the "
            f"preserved property {adapter.get('preserves') or []} at "
            f"the declared scope; omitted information is not "
            f"certified: {omitted}; domain restriction: "
            f"{adapter.get('restriction') or 'none declared'}")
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
        if not ref.get(key):
            result.reasons.append(
                f"rejected: reference representation is missing {key!r}")
            return result
    relation = ref.get("relation", "iff")
    if relation not in _RELATIONS:
        result.reasons.append(
            f"rejected: relation {relation!r} is not one of "
            f"{sorted(_RELATIONS)}")
        return result
    if binding.declaration not in ref["target"]:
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
    body = (f"({ref['proposition']}) {_RELATIONS[relation]} "
            f"({ref['target']})")
    return _check_theorem(project_root, binding, binding.native_theorem,
                          ref["binder"], body)


__all__ = [
    "LEANPROOF_PROTOCOL", "PERMITTED_AXIOMS", "LeanProofResult",
    "verify_route_b", "verify_route_c",
]
