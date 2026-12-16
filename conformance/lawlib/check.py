"""Run from any working directory. CI uses the repository's pinned toolchain."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from oracle import HERE, LIB, main as oracle
from replay import materialize, run

EXPECTED = {
    "Deontic.KD": 64, "Deontic.Best": 64, "Defeasible": 16, "Temporal": 240,
    "Modal": 80, "Epistemic": 128, "Causal": 8, "Counterfactual.Closest": 64,
    "Counterfactual.Structural": 32, "Spatial": 81, "Probabilistic": 27,
}


def main():
    if not __debug__:
        sys.exit("Checks require Python assertions")
    profiles = json.loads((HERE / "profiles.json").read_text())
    assert len(profiles) == len(EXPECTED) == len({p["namespace"] for p in profiles})
    assert {p["namespace"] for p in profiles} == set(EXPECTED)
    for p in profiles:
        assert p["version"] == 1 and p["scope"].strip()
        assert p["fixture"] in {"P0.lean", "P1.lean", "P2.lean"}
    subprocess.run(["lake", "build"], cwd=LIB, check=True)
    for script in ("replay.py", "consumer.py", "oracle.py"):
        result = subprocess.run([sys.executable, "-O", str(HERE / script)],
                                capture_output=True, text=True)
        assert result.returncode and "require Python assertions" in result.stderr, script
    counts = oracle()
    assert dict(counts) == EXPECTED, counts
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        audit = root / "Audit.lean"
        modules = {p.get("module", "LawLib." + p["namespace"]) for p in profiles}
        names = []
        for module in sorted(modules | {"LawLib.Composition", "LawLib.Reasoning.Frame"}):
            code = (LIB / (module.replace(".", "/") + ".lean")).read_text()
            assert not re.search(r"\b(sorry|admit|axiom|native_decide)\b", code), module
            namespace = []
            for line in code.splitlines():
                if line.startswith("namespace "):
                    namespace.append(line.split()[1])
                elif line.startswith("end "):
                    namespace.pop()
                elif line.startswith("theorem "):
                    names.append(".".join(namespace + [line.split()[1]]))
        assert len(names) >= 38 and len(set(names)) == len(names), names
        audit.write_text("import LawLib.Reasoning\n" +
                         "".join(f"#print axioms {n}\n" for n in names))
        audit_run = subprocess.run(["lake", "env", "lean", str(audit)], cwd=LIB,
                                   capture_output=True, text=True, check=True)
        for row in audit_run.stdout.splitlines():
            if "depends on axioms:" in row:
                axioms = row.split("[", 1)[1].rstrip("]").split(", ")
                assert set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}, row
        assert sum("axioms" in s for s in audit_run.stdout.splitlines()) == len(names)
        for fixture in ["Legacy", "P0", "P1", "P2"]:
            subprocess.run(["lake", "env", "lean", str(HERE / (fixture + ".lean"))],
                           cwd=LIB, check=True)
        print(f"{len(names)} theorem closures checked", flush=True)
        project = root / "pilot"
        materialize(project, profiles)
        run(project)
        print("| Profile | Oracle cases | Replay |")
        print("|---|---:|---|")
        for name in sorted(counts):
            print(f"| {name} | {counts[name]} | passed |")


if __name__ == "__main__":
    main()
