"""Reproduce the narrow bilingual pilot on a temporary, pinned consumer snapshot."""
from replay import HERE, ROOT, run
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REV = "2d2bda4ded398e22752731b222b742167dafb563"


def pilot(root):
    shutil.copytree(ROOT / "lean/LawLib/LawLib", root / "LawLib")
    shutil.copy(HERE / "Consumer.lean", root / "Pilot.lean")
    (root / "lakefile.toml").write_text(
        'name = "pilot"\ndefaultTargets = ["Pilot"]\n'
        '[[lean_lib]]\nname = "CaLaw"\n[[lean_lib]]\nname = "LawLib"\n'
        '[[lean_lib]]\nname = "Pilot"\n')
    bundle = json.loads((root / "semantic/interpretations/ita-122.7-2.json").read_text())
    sources = []
    for span in bundle["spans"]:
        raw = span["text"].encode()
        assert hashlib.sha256(raw).hexdigest() == span["sha256"]
        revision = bundle["snapshot_revision"]
        folder = root / "semantic/sources" / span["source_id"] / revision
        folder.mkdir(parents=True, exist_ok=True)
        (folder / (span["language"] + ".txt")).write_bytes(raw)
        sources.append(dict(source_id=span["source_id"], language=span["language"],
                            revision=revision, sha256=span["sha256"]))
    assert {s["language"] for s in sources} == {"en", "fr"}
    binding = dict(protocol="semantica-binding/1", semantic_id="pilot.report",
        project_id="lawlib-pilot", project_revision=REV, lean_module="Pilot",
        declaration="Pilot.policy", route="C", native_theorem="Pilot.correspondence",
        interpretation_bundle_id="synthetic-report-v1", sources=sources,
        expected_scope="Synthetic report iff positive single formula at ANI zero, whole dollars",
        reference_representation=dict(binder="wi : Nat", proposition="Pilot.reference wi = true",
                                      relation="iff", target="Pilot.policy wi = true"),
        assumptions=[], domain={}, dependencies=[], variable_mapping={})
    (root / "semantic/bindings.json").write_text(json.dumps([binding]))
    (root / "semantica.toml").write_text('[bindings]\nmanifest = "semantic/bindings.json"\n')
    subprocess.run(["lake", "build"], cwd=root, check=True)
    run(root)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        with subprocess.Popen(["git", "-C", sys.argv[1], "archive", REV, "CaLaw/Rules",
                "CaLaw/Rules.lean", "CaLaw/Semantics", "lean-toolchain",
                "semantic/interpretations/ita-122.7-2.json"], stdout=subprocess.PIPE) as archive:
            subprocess.run(["tar", "-x", "-C", tmp], stdin=archive.stdout, check=True)
            assert archive.wait() == 0
        pilot(Path(tmp))
