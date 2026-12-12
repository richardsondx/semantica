"""Statute files under statutes/: the zero-trust check.

Every statute file must carry a meta file with the official
source URI, the verbatim text, an attested validity window, and
the Lean symbol; the text must match its benchmark100 entry
character for character; the Lean file must compile against
LawLib with no sorry and no unapproved axioms. The check itself
lives in tools/check_statutes.py and runs in CI as its own step.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.check_statutes import check_statutes  # noqa: E402


@pytest.mark.skipif(
    not (ROOT / "lean" / "LawLib" / ".lake" / "build" / "lib"
         / "lean" / "LawLib.olean").exists()
    and not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="no lake available to build LawLib")
def test_all_statute_files_pass_the_check():
    assert check_statutes() == []
