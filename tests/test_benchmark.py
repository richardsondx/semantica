"""The benchmark corpus, enforced in the suite.

Every entry in benchmark/corpus.json is one test. Expectations in
the corpus were committed before the first recorded run; this file
keeps them binding on every commit.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmark"))

from run_benchmark import run_entry  # noqa: E402

CORPUS = json.loads((ROOT / "benchmark" / "corpus.json").read_text())


@pytest.mark.parametrize("entry", CORPUS["entries"],
                         ids=[e["id"] for e in CORPUS["entries"]])
def test_benchmark_entry(entry):
    status, problems = run_entry(entry)
    assert status == "PASS", f"{entry['id']}: {problems}"
