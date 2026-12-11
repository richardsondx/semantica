"""The hardest-case example: false contradiction, dropped negation,
real contradiction, open texture. Runs in CI on every commit."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "examples" / "hardest-case"))


def test_hardest_case_all_five():
    import run_hardest_case
    results = run_hardest_case.run()
    assert len(results) == 5
    for _title, result, expected, ok in results:
        state = result.state if hasattr(result, "state") else result
        assert state == expected
        assert ok
