"""Phase 3, Gap 8: the toolchain compatibility matrix.

The machine-readable matrix (semantica/toolchains.json) must claim
only what is tested: v4.36.0 tested for the root package, the
exporter, and a consumer project; the v4.23.0 consumer route is
not yet verified, with the Rat limit named. No other toolchain is
claimed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.workspace import (  # noqa: E402
    load_toolchain_matrix, tested_consumer_toolchains)

ROOT = Path(__file__).resolve().parents[1]


def test_matrix_schema_and_tested_rows():
    matrix = load_toolchain_matrix()
    assert matrix["schema"] == "semantica-toolchains/1"
    tested = {(r["toolchain"], r["role"]) for r in matrix["toolchains"]
              if r["status"] == "tested"}
    assert ("leanprover/lean4:v4.36.0",
            "semantica-root-package-and-exporter") in tested
    assert ("leanprover/lean4:v4.36.0", "consumer-project") in tested
    # Nothing else is claimed tested.
    assert tested == {
        ("leanprover/lean4:v4.36.0",
         "semantica-root-package-and-exporter"),
        ("leanprover/lean4:v4.36.0", "consumer-project"),
    }
    assert tested_consumer_toolchains() == ["leanprover/lean4:v4.36.0"]


def test_v423_row_is_honest_about_the_rat_limit():
    matrix = load_toolchain_matrix()
    rows = [r for r in matrix["toolchains"]
            if r["toolchain"] == "leanprover/lean4:v4.23.0"]
    assert rows and all(r["status"] == "not_yet_verified" for r in rows)
    assert any("Rat" in r["evidence"] for r in rows)


def test_doc_states_the_same_rows():
    doc = (ROOT / "docs" / "TOOLCHAIN_COMPATIBILITY.md").read_text()
    assert "v4.36.0" in doc and "Tested" in doc
    assert "v4.23.0" in doc and "Not yet verified" in doc
    assert "Rat" in doc
    # The JSON the doc points at is the one the bridge loads.
    raw = json.loads((ROOT / "semantica" / "toolchains.json").read_text())
    assert raw["schema"] == "semantica-toolchains/1"
