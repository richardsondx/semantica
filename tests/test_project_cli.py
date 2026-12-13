"""Phase 4, Gap 12: the CLI project workflow.

init writes semantica.toml plus a bindings skeleton; doctor reports
toolchain, Lake config, and protocol versions with mismatches
named; discover lists bindings and workspace declarations;
check --changed verifies only bindings whose freshness inputs
changed (hash comparison against stored envelopes); report emits
JSON with the 13 dimensions per binding.

The Lean-backed tests run on a copy of the fixture consumer project
and are skipped when the elan/Lake toolchain is unavailable.
"""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from semantica.api import DIMENSIONS  # noqa: E402
from semantica.cli import main  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "consumer_project"
HAS_LAKE = (Path.home() / ".elan" / "bin" / "lake").exists()


def run_cli(capsys, *argv):
    code = main(list(argv))
    out = capsys.readouterr().out
    return code, out


@pytest.fixture()
def project_copy(tmp_path):
    dst = tmp_path / "consumer"
    shutil.copytree(FIXTURE, dst, ignore=shutil.ignore_patterns(
        ".lake", "__pycache__", "semantic/envelopes"))
    return dst


# ------------------------------------------------------------------ init

def test_init_writes_config_and_bindings_skeleton(tmp_path, capsys):
    target = tmp_path / "proj"
    code, out = run_cli(capsys, "init", str(target), "--json")
    assert code == 0
    payload = json.loads(out)
    assert "semantica.toml" in payload["created"]
    assert (target / "semantica.toml").exists()
    config = (target / "semantica.toml").read_text()
    assert "semantica-sdk/1" in config
    assert "semantica-binding/1" in config
    assert (target / "semantic" / "bindings.json").exists()
    assert (target / "semantic" / "bindings").is_dir()
    assert (target / "semantic" / "sources").is_dir()
    assert (target / "semantic" / "envelopes").is_dir()
    # The legacy demo scaffold still works (existing init contract).
    assert (target / "source.txt").exists()
    assert (target / "model.lean").exists()


def test_init_does_not_overwrite_existing_config(tmp_path, capsys):
    target = tmp_path / "proj"
    assert main(["init", str(target)]) == 0
    capsys.readouterr()
    first = (target / "semantica.toml").read_text()
    code, out = run_cli(capsys, "init", str(target), "--json")
    assert code == 0
    assert "semantica.toml" in json.loads(out)["skipped"]
    assert (target / "semantica.toml").read_text() == first


# ---------------------------------------------------------------- doctor

def test_doctor_healthy_on_fixture(project_copy, capsys):
    assert main(["init", str(project_copy)]) == 0
    capsys.readouterr()
    code, out = run_cli(capsys, "doctor", str(project_copy), "--json")
    assert code == 0
    payload = json.loads(out)
    assert payload["healthy"] is True
    assert payload["problems"] == []
    assert payload["toolchain"] == "leanprover/lean4:v4.36.0"
    assert payload["toolchain_tested"] is True
    assert payload["lakefile"] == "lakefile.lean"
    assert payload["sdk_protocol_version"] == "semantica-sdk/1"
    assert payload["bindings_found"] == 2


def test_doctor_names_toolchain_mismatch(tmp_path, capsys):
    (tmp_path / "lakefile.lean").write_text(
        "import Lake\nopen Lake DSL\npackage p where\n")
    (tmp_path / "lean-toolchain").write_text("leanprover/lean4:v4.23.0\n")
    assert main(["init", str(tmp_path)]) == 0
    capsys.readouterr()
    code, out = run_cli(capsys, "doctor", str(tmp_path), "--json")
    assert code == 2
    payload = json.loads(out)
    assert payload["healthy"] is False
    assert payload["toolchain"] == "leanprover/lean4:v4.23.0"
    assert payload["toolchain_tested"] is False
    assert any("toolchain mismatch" in p and "v4.23.0" in p
               for p in payload["problems"])


def test_doctor_names_missing_config(tmp_path, capsys):
    code, out = run_cli(capsys, "doctor", str(tmp_path), "--json")
    assert code == 2
    payload = json.loads(out)
    assert any("semantica.toml" in p for p in payload["problems"])
    assert any("lean-toolchain" in p for p in payload["problems"])


# -------------------------------------------------------------- discover

def test_discover_lists_bindings_and_declarations(project_copy, capsys):
    code, out = run_cli(capsys, "discover", str(project_copy), "--json")
    assert code == 0
    payload = json.loads(out)
    ids = {b["semantic_id"] for b in payload["bindings"]}
    assert ids == {"residency.adapter", "residency.native"}
    names = {d["name"] for d in payload["declarations"]}
    assert "Consumer.Residency.isResident" in names
    assert "Consumer.Residency.ResidencyStatus" in names
    assert "Consumer.Rules.eligible" in names


# --------------------------------------------------------- check --changed

@pytest.mark.skipif(not HAS_LAKE, reason="no elan/lake toolchain available")
def test_check_changed_verifies_then_skips_fresh_then_selective(
        project_copy, capsys):
    code, out = run_cli(capsys, "check", "--changed",
                        "--project", str(project_copy), "--json")
    assert code == 0, out
    payload = json.loads(out)
    assert payload["method"].startswith("hash comparison")
    by_id = {b["semantic_id"]: b for b in payload["bindings"]}
    assert by_id["residency.adapter"]["state"] == "VERIFIED"
    assert by_id["residency.adapter"]["action"] == "verified"
    assert by_id["residency.native"]["state"] == "VERIFIED"
    assert (project_copy / "semantic" / "envelopes" /
            "residency.adapter.json").exists()

    # Second run: nothing changed, nothing re-verified.
    code, out = run_cli(capsys, "check", "--changed",
                        "--project", str(project_copy), "--json")
    assert code == 0, out
    by_id = {b["semantic_id"]: b
             for b in json.loads(out)["bindings"]}
    assert all(b["action"] == "skipped_fresh" for b in by_id.values())

    # Change only the adapter binding's interpretation: only it is
    # re-verified, and the changed input is named.
    manifest = project_copy / "semantic" / "bindings.json"
    data = json.loads(manifest.read_text())
    data[0]["reference_representation"] = \
        "Nat code: 1 = resident, 2 = deemedResident, 0 = nonResident (v2)"
    manifest.write_text(json.dumps(data))
    code, out = run_cli(capsys, "check", "--changed",
                        "--project", str(project_copy), "--json")
    assert code == 0, out
    by_id = {b["semantic_id"]: b
             for b in json.loads(out)["bindings"]}
    assert by_id["residency.adapter"]["action"] == "verified"
    assert by_id["residency.adapter"]["changed"] == \
        ["interpretation_sha256"]
    assert by_id["residency.native"]["action"] == "skipped_fresh"


# ---------------------------------------------------------------- report

@pytest.mark.skipif(not HAS_LAKE, reason="no elan/lake toolchain available")
def test_report_emits_13_dimensions_per_binding(project_copy, capsys):
    code, _ = run_cli(capsys, "check", "--changed",
                      "--project", str(project_copy), "--json")
    assert code == 0
    code, out = run_cli(capsys, "report", str(project_copy), "--json")
    assert code == 0, out
    payload = json.loads(out)
    assert len(payload["bindings"]) == 2
    for entry in payload["bindings"]:
        assert set(entry["dimensions"]) == set(DIMENSIONS)
        assert entry["state"] == "VERIFIED"
        assert entry["freshness"]["status"] == "fresh"
        assert entry["dimensions"]["formal_correspondence"]["status"] \
            == "verified"


def test_report_without_envelopes_is_not_checked(tmp_path, capsys):
    code, out = run_cli(capsys, "report", str(tmp_path), "--json")
    assert code == 0
    assert json.loads(out)["bindings"] == []
