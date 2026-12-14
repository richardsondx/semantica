"""Release gates from the external Harbor, Kiln and snapshot probes."""
import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from semantica.api import SemanticProject, VerificationResult
from semantica.binding import validate_binding
from semantica.envelope import build_envelope, check_integrity
from semantica.extensions import (
    BackendEvidence, ExtensionDescriptor, ExtensionError, ExtensionRegistry,
    GroundingProposal, PROTOCOL_VERSION, SourceDocument,
)
from semantica.project import check_changed, report, source_text_for
from semantica.registry import make_urn, resolve_dependency, write_snapshot
from semantica.sir import Expr, int_domain


def test_unit_guards_include_premises_and_alternatives(tmp_path):
    project = SemanticProject.open(tmp_path)
    k = int_domain("k", 270, 280, "K")
    threshold = Expr.compare("k", ">=", 280)
    wrong = Expr.compare("k", "<", 280, "C")
    result = project.verify_expressions(threshold, Expr.const(False), k, assumptions=[wrong])
    assert result.state == "UNSUPPORTED"
    assert project.check_competing([threshold, wrong], k).state == "UNSUPPORTED"
    assert project.check_competing([threshold, threshold], k,
                                   assumptions=[Expr.const(False)]).state == "INCONSISTENT"
    result = project.verify_expressions(threshold, Expr.const(False), k,
                                        assumptions=[Expr.compare("k", "<", 554, "K")])
    assert result.counterexample == {"k": 280}
    assert project.verify_expressions(Expr("causes"), threshold, k).state == "UNSUPPORTED"
    assert project.verify_expressions(Expr.compare("k", "=", 0), threshold, k).state == "UNSUPPORTED"
    pytest.importorskip("z3")
    from semantica.smt import check_equivalence_smt
    assert check_equivalence_smt(threshold, Expr.const(False), k, [wrong]).state == "UNSUPPORTED"


@pytest.mark.parametrize("state", ["VERIFIED", "INSUFFICIENT", "REFUTED"])
def test_synthetic_envelope_cannot_promote_a_snapshot(tmp_path, state):
    envelope = build_envelope(VerificationResult(state), declaration="Missing.target",
                              binding_id="fake", module="Missing")
    assert check_integrity(envelope) == (True, [])
    write_snapshot(tmp_path, project="foreign", revision="1", artifacts=[{
        "semantic_id": "fake", "declaration": "Missing.target", "lean_module": "Missing",
        "artifact": {"reference_representation": "False", "envelope": envelope}}])
    result = resolve_dependency(make_urn("foreign", "fake", "1"), tmp_path)
    assert result["verified"] is False


def test_extension_contract_and_pinned_source(tmp_path):
    class Provider:
        def fetch(self, source_id, revision):
            return SourceDocument(source_id, revision, text, digest)

        def propose(self, doc):
            return GroundingProposal(expr=Expr.compare("picks", ">=", 5),
                                     evidence_spans=[doc.text])

    text = "A float crosses at least five picks."
    digest = hashlib.sha256(text.encode()).hexdigest()
    registry = ExtensionRegistry()
    pin = ExtensionDescriptor("loom", "1", PROTOCOL_VERSION, ("source", "grounding"))
    with pytest.raises(ExtensionError):
        registry.register(pin, object())
    registry.register(pin, Provider())
    with pytest.raises(ExtensionError):
        registry.register(ExtensionDescriptor("bad", "1", PROTOCOL_VERSION,
                                              ("source",), ("loom@2",)), Provider())
    for payload in (None, {"state": "VERIFIED"}, {"envelope": {}}):
        with pytest.raises(ExtensionError):
            BackendEvidence("proof", proof=payload)
    project = SemanticProject.open(tmp_path)
    args = dict(source_provider="loom", grounding_provider="loom", source_id="rule",
                revision="1", candidate=Expr.compare("picks", ">", 5),
                domain=int_domain("picks", 0, 9))
    assert project.verify_with_providers(registry, sha256="bad", **args).state == "INSUFFICIENT"
    checked = project.verify_with_providers(registry, sha256=digest, **args)
    assert checked.state == "REFUTED" and checked.counterexample == {"picks": 5}


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "project"
    shutil.copytree(Path(__file__).parent / "fixtures/consumer_project", root,
                    ignore=shutil.ignore_patterns(".lake", ".semantica-check-*"))
    original = root / "semantic/bindings.json"
    binding = json.loads(original.read_text())[0]
    original.unlink()
    (root / "custom.json").write_text(json.dumps([binding]))
    (root / "semantica.toml").write_text(
        '[bindings]\nmanifest = "custom.json"\nenvelopes = "records"\n')
    return root


def test_schema_and_source_pins(workspace):
    binding, = SemanticProject.open(workspace).list_bindings()
    manifest = binding.to_json()
    for key, value in (("domain", "none"), ("adapter", None), ("assumptions", 42)):
        assert validate_binding(dict(manifest, **{key: value}))
    del manifest["protocol"]
    assert validate_binding(manifest)
    binding.sources[0]["sha256"] = "0" * 64
    assert source_text_for(workspace, binding) is None
    assert (workspace / "semantic/sources/residency.txt").is_file()


requires_lean = pytest.mark.skipif(not shutil.which("lake"), reason="requires Lake")


@requires_lean
def test_positive_replay_and_negative_resealed_scope(workspace, tmp_path):
    project = SemanticProject.open(workspace)
    binding, = project.list_bindings()
    result, = check_changed(workspace)["bindings"]
    assert result["state"] == "VERIFIED"
    assert result["envelope"] == "records/residency.adapter.json"
    envelope = json.loads((workspace / result["envelope"]).read_text())
    assert envelope["scope"] == envelope["proof"]["expected_statement"]
    assert envelope["dimensions"]["domain_restrictions_and_assumptions"]["status"] == "not_checked"
    assert not project.replay_envelope(envelope)[0]
    urn = make_urn(binding.project_id, binding.semantic_id, binding.project_revision)
    snapshot = tmp_path / "snapshot"
    write_snapshot(snapshot, project=binding.project_id, revision=binding.project_revision,
                   artifacts=[dict(semantic_id=binding.semantic_id,
                                   lean_module=binding.lean_module, declaration=binding.declaration,
                                   artifact=dict(reference_representation=binding.reference_representation,
                                                 envelope=envelope))])
    assert not resolve_dependency(urn, snapshot)["verified"]
    assert resolve_dependency(urn, snapshot, trusted_project=workspace)["verified"]
    edited = dict(envelope, scope="all obligations")
    del edited["envelope_id"]
    edited["envelope_id"] = hashlib.sha256(
        json.dumps(edited, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    assert check_integrity(edited)[0]
    assert not project.replay_binding(edited)[0]
    (workspace / "Consumer/Basic.lean").write_text("def broken : Nat := false")
    entry, = report(workspace)["bindings"]
    assert entry["freshness"]["status"] == "stale" and entry["state"] != "VERIFIED"
    assert check_changed(workspace)["bindings"][0]["state"] == "INSUFFICIENT"


@requires_lean
def test_real_lean_proxy_and_trivial_mismatch(workspace):
    source = workspace / "Consumer/Residency.lean"
    with source.open("a") as out:
        out.write("""
namespace Consumer.Residency
def isResidentProxy (_ : ResidencyStatus) : Prop := True
theorem proxy (_ : ResidencyStatus) : True ↔ True := Iff.rfl
theorem trivialForAll (_ : ResidencyStatus) : True := True.intro
end Consumer.Residency
""")
    binding, = SemanticProject.open(workspace).list_bindings()
    base = binding.to_json()
    ns = "Consumer.Residency."
    fake = copy.deepcopy(base)
    fake["adapter"].update(preserved_proposition="True", proof_theorem=ns+"trivialForAll")
    fake["semantic_id"] = "fake"
    fake["adapter"]["target_declaration"] = fake["declaration"] = "Missing.target"
    codec = copy.deepcopy(base)
    codec["adapter"]["encode_declaration"] = "Missing.encode"
    native = dict(base, route="C", semantic_id="proxy", adapter=None, adapter_id=None,
                  native_theorem=ns+"proxy", reference_representation=dict(
                      binder="s : Consumer.Residency.ResidencyStatus", proposition="True",
                      target=ns+"isResidentProxy s", relation="iff"))
    (workspace / "custom.json").write_text(json.dumps([fake, codec, native]))
    results = check_changed(workspace)["bindings"]
    assert len(results) == 3
    assert all(r["state"] == "INSUFFICIENT" for r in results)


def test_source_language_and_revision_are_distinct(workspace):
    binding, = SemanticProject.open(workspace).list_bindings()
    binding.sources = []
    for language, source in (("en", "source"), ("fr", "texte")):
        path = workspace / "semantic/sources/rule/3" / (language + ".txt")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
        binding.sources.append(dict(source_id="rule", revision="3", language=language,
                                    sha256=hashlib.sha256(source.encode()).hexdigest()))
    assert source_text_for(workspace, binding) == "source\ntexte"
    binding.sources[0]["revision"] = "4"
    assert source_text_for(workspace, binding) is None


def test_unsupported_prose_and_invalid_project_protocol(workspace):
    project = SemanticProject.open(workspace)
    assert project.verify("The shed reverses.", "x > 0").state == "UNSUPPORTED"
    with (workspace / "semantica.toml").open("a") as out:
        out.write('[protocols]\nbinding = "unknown"\n')
    assert check_changed(workspace)["bindings"][0]["state"] == "UNSUPPORTED"


@requires_lean
def test_nondefault_module_freshness(workspace):
    """Default targets can succeed while the bound module is stale."""
    from semantica.workspace import resolve_declaration

    lakefile = workspace / "lakefile.lean"
    lakefile.write_text(lakefile.read_text().replace(
        "@[default_target]", "@[default_target]\nlean_lib Other where\n"))
    (workspace / "Other.lean").write_text("def unrelated := 1\n")
    basic = workspace / "Consumer/Basic.lean"
    original = basic.read_text()
    rules = workspace / "Consumer/Rules.lean"
    rules.write_text(rules.read_text() + """
namespace Consumer.Rules
theorem exactRule (age : Nat) : age ≥ 18 ↔ eligible age := Iff.rfl
end Consumer.Rules
""")
    manifest = workspace / "custom.json"
    binding, = json.loads(manifest.read_text())
    binding.update(semantic_id="rules.age", lean_module="Consumer.Rules",
                   declaration="Consumer.Rules.eligible", expected_scope="age threshold",
                   route="C", native_theorem="Consumer.Rules.exactRule",
                   adapter=None, adapter_id=None, reference_representation=dict(
                       binder="age : Nat", proposition="age ≥ 18", relation="iff",
                       target="Consumer.Rules.eligible age"))
    manifest.write_text(json.dumps([binding]))
    record, = check_changed(workspace)["bindings"]
    assert record["state"] == "VERIFIED", record
    proof = json.loads((workspace / record["envelope"]).read_text())
    project = SemanticProject.open(workspace)
    assert project.replay_binding(proof)[0]

    basic.write_text(original.replace("≥ 18", "≥ 19"))
    for build in (False, True):
        result = resolve_declaration(workspace, binding["lean_module"],
                                     binding["declaration"], build=build)
        assert result.status == "operational_error" and result.sir is None
    assert not project.replay_binding(proof)[0]
    failed, = check_changed(workspace)["bindings"]
    assert failed["state"] == "INSUFFICIENT"
    assert "declaration_fingerprint" in failed["changed"]
    basic.write_text(original)
    assert project.replay_binding(proof)[0]
