"""Materialize an isolated public route C project and replay every binding."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

# The consumer pilot imports this module before validating its own evidence.
if not __debug__:
    sys.exit("LawLib proof checks require Python assertions")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from semantica.api import SemanticProject
from semantica.project import check_changed


def materialize(root, profiles):
    shutil.copytree(ROOT / "lean/LawLib", root, ignore=shutil.ignore_patterns(".lake"))
    # Make the opt-in library part of this consumer's default build, even after lake clean.
    (root / "LawLib.lean").write_text("import LawLib.Reasoning\n")
    subprocess.run(["lake", "build"], cwd=root, check=True)
    bindings = []
    for profile in profiles:
        name = profile["namespace"]
        ns = "LawLib." + name
        sid = name.lower()
        fixture = (HERE / profile["fixture"]).read_bytes()
        raw = json.dumps(dict(profile, fixture_sha256=hashlib.sha256(fixture).hexdigest()),
                         sort_keys=True, ensure_ascii=False)
        source = root / "semantic/sources" / sid / "1/en.txt"
        source.parent.mkdir(parents=True)
        source.write_text(raw, encoding="utf-8")
        bindings.append(dict(
            protocol="semantica-binding/1", semantic_id=sid, project_id="lawlib",
            project_revision="1", lean_module=profile.get("module", ns),
            declaration=ns + ".check", route="C", native_theorem=ns + ".correct",
            interpretation_bundle_id=sid + "-spec", expected_scope=profile["scope"],
            sources=[dict(source_id=sid, revision="1", language="en",
                          sha256=hashlib.sha256(raw.encode()).hexdigest())],
            reference_representation=dict(binder="q : " + ns + ".Query",
                proposition=ns + ".holds q", relation="iff",
                target=ns + ".check q = " + profile.get("positive", "true")),
            variable_mapping={}, domain={}, assumptions=[], dependencies=[]))
    (root / "semantic/bindings.json").write_text(json.dumps(bindings, indent=2))
    (root / "semantica.toml").write_text('[bindings]\nmanifest = "semantic/bindings.json"\n')


def run(root):
    project = SemanticProject.open(root)
    rows = check_changed(root)["bindings"]
    assert len(rows) == len(project.list_bindings()) > 0
    for row in rows:
        assert row["state"] == "VERIFIED", row
        envelope = json.loads((root / row["envelope"]).read_text())
        ok, errors = project.replay_binding(envelope)
        assert ok, errors
        assert not project.replay_binding(dict(envelope, scope="unbounded validity"))[0]
        print(row["semantic_id"], "verified, replayed, rejected edited scope", flush=True)
    # The stored certificate also fails if the binding names a different theorem.
    manifest = root / "semantic/bindings.json"
    saved = manifest.read_bytes()
    edited = json.loads(saved)
    edited[0]["native_theorem"] = "Missing.changed_theorem"
    first = json.loads((root / rows[0]["envelope"]).read_text())
    try:
        manifest.write_text(json.dumps(edited))
        assert not SemanticProject.open(root).replay_binding(first)[0]
    finally:
        manifest.write_bytes(saved)
    binding = project.list_bindings()[0]
    pin = binding.sources[0]
    source = (root / "semantic/sources" / pin["source_id"] / pin["revision"]
              / (pin["language"] + ".txt"))
    original = source.read_bytes()
    try:
        source.write_bytes(original + b" ")
        assert not project.replay_binding(first)[0]
    finally:
        source.write_bytes(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, help="keep generated project in a new directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = args.project.resolve() if args.project else Path(temp) / "project"
        materialize(root, json.loads((HERE / "profiles.json").read_text()))
        run(root)
