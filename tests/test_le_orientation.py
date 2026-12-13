"""Phase 6 regression: `≤` must export like `≥`.

Phase 5 found the asymmetry on Consumer C: a declaration written
``dose ≤ 500`` was refused ("structure projection outside the
fragment") while the same proposition written ``500 ≥ dose``
exported. Cause: ``LE.le`` and ``LT.lt`` are also structure
projection functions (the fields of the ``LE`` and ``LT`` classes),
so the exporter's projection pre-check swallowed them before the
comparison dispatch ran. ``GE.ge`` is a plain definition, so the
flipped orientation never hit the clash.

The fix sends all four comparison constants straight to the
dispatch. These tests pin both orientations, over plain variables,
structure projections, and Int, to the identical SIR.

Skipped when the elan/Lake toolchain is unavailable.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from semantica.workspace import resolve_declaration  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "le_project"

pytestmark = pytest.mark.skipif(
    not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="no elan/lake toolchain available")


def resolve(name):
    return resolve_declaration(FIXTURE, "Le.Basic", f"Le.{name}")


def test_le_and_ge_orientations_export_identically():
    le = resolve("leVar")
    ge = resolve("geVar")
    assert le.status == "ok", le.reason
    assert ge.status == "ok", ge.reason
    assert le.sir == {"kind": "compare", "var": "dose",
                      "op": "<=", "value": 500}
    assert le.sir == ge.sir


def test_le_and_ge_over_structure_projection_export_identically():
    le = resolve("leProj")
    ge = resolve("geProj")
    assert le.status == "ok", le.reason
    assert ge.status == "ok", ge.reason
    assert le.sir == {"kind": "compare", "var": "p.dose",
                      "op": "<=", "value": 500}
    assert le.sir == ge.sir


def test_lt_exports():
    lt = resolve("ltVar")
    assert lt.status == "ok", lt.reason
    assert lt.sir == {"kind": "compare", "var": "dose",
                      "op": "<", "value": 500}


def test_le_over_int_exports():
    le = resolve("leInt")
    assert le.status == "ok", le.reason
    assert le.sir == {"kind": "compare", "var": "dose",
                      "op": "<=", "value": 500}
