"""Public phrase-level diagnostics. Exclude from independent case accuracy."""
import json

from .run_sclb import HERE, evaluate_fixture
from .validate_bundle import validate_bundle


def run():
    manifest = json.loads((HERE / "manifest.json").read_text())
    validation = {c["id"] for c in manifest["cases"] if c["split"] == "val"
                  and c["expected_regime"] == "EXPECT_REFUSE"}
    results = {}
    for path in sorted((HERE / "probes").glob("*.json")):
        fx = json.loads(path.read_text())
        errors = validate_bundle(fx)
        if errors or fx["id"] in results or path.stem != fx["id"]:
            raise ValueError((path, errors))
        results[fx["id"]] = evaluate_fixture(fx)
    if results.keys() != validation:
        raise ValueError("missing or unexpected validation refusal probes")
    return results


if __name__ == "__main__":
    rows = run()
    print(json.dumps(rows, indent=2))
    raise SystemExit(int(any(False in r.values() for r in rows.values())))
