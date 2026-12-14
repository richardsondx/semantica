"""Toolchain compatibility matrix (Gap 8; v4.23.0 route added
by the TC423 track).

The machine-readable matrix (semantica/toolchains.json) must claim
only what is tested: v4.36.0 tested for the root package, the
exporter, and a consumer project; v4.23.0 tested for the exporter
(per-toolchain variant build) and for consumer projects in the
Nat/Int/Bool fragment only, with the Rat limit named in the
evidence. No other toolchain is claimed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.workspace import (  # noqa: E402
    load_toolchain_matrix, tested_consumer_toolchains as consumer_toolchains)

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
        ("leanprover/lean4:v4.23.0", "exporter"),
        ("leanprover/lean4:v4.23.0", "consumer-project"),
    }
    assert consumer_toolchains() == [
        "leanprover/lean4:v4.23.0", "leanprover/lean4:v4.36.0"]


def test_v423_row_is_honest_about_the_rat_limit():
    matrix = load_toolchain_matrix()
    rows = [r for r in matrix["toolchains"]
            if r["toolchain"] == "leanprover/lean4:v4.23.0"]
    assert rows and all(r["status"] == "tested" for r in rows)
    # The tested claim stays scoped: the Rat limit and the
    # fragment limit must be named in the evidence, so the row
    # cannot be read as unrestricted v4.23.0 compatibility.
    consumer = [r for r in rows if r["role"] == "consumer-project"]
    assert consumer and "Rat" in consumer[0]["evidence"]
    assert "Nat/Int/Bool fragment" in consumer[0]["evidence"]


def test_doc_states_the_same_rows():
    doc = (ROOT / "docs" / "TOOLCHAIN_COMPATIBILITY.md").read_text()
    assert "v4.36.0" in doc and "Tested" in doc
    assert "v4.23.0" in doc and "Tested, Nat/Int/Bool fragment" in doc
    assert "Rat" in doc
    # The JSON the doc points at is the one the bridge loads.
    raw = json.loads((ROOT / "semantica" / "toolchains.json").read_text())
    assert raw["schema"] == "semantica-toolchains/1"
