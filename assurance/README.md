# Reproduce the benchmark

Use a trusted checkout with Python 3.11 and elan on PATH. From the repository root run

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r assurance/requirements.txt
elan toolchain install "$(cat lean/export/lean-toolchain)"
python -m assurance.run
```

The command builds the exporter, runs the checks and compares the published data, charts and roadmap byte for byte, including the generated section of the project README. It requires no API key, model call, private document or human scoring. Lean compilation executes code. Use only trusted checkouts.

For a separate run record, append `--output /path/to/new-directory`. That directory receives runtime versions and measured data. A failed check returns nonzero and writes a failure record there. CI retains the run directory under the commit SHA. The [manifest](results/manifest.json) pins local inputs and the raw results by SHA-256. The pinned [protocol](PROTOCOL.md) and [truth functions](oracle.py) were committed at `b66c189` before the new measurements. This is a public development benchmark, not an externally administered evaluation.

## How to read the charts

[Statutory reach](results/coverage.svg) · [Error detection](results/outcomes.svg) · [Baseline](results/baseline.svg)

1. **Statutory reach.** The bar partitions the 139 excerpts by the corpus classification and local mutation outcomes. The [roadmap](results/roadmap.md) lists every row. The local checker uses curated phrase maps. A priority marker flags an outside dependency. An unmarked row can still be incomplete. The separate comparison count includes partially understood text.
2. **Strict checking.** The [per-provision records](results/provisions.json) list the original candidate first and then edits in corpus order. Only 78 provisions supply both a proposed model and mutations. The strict checker verified two of the original models and declined 76. A decline earns no credit for detecting errors.
3. **Controlled comparison.** Five templates cover age, hours, intervals, citizenship and accompaniment. At each threshold from 16 through 55, one direct reading and one equivalent reformulation must pass. Three edits must fail with a real witness. All ages 0–150, hours 0–168 and applicable Boolean assignments are enumerated. The [specification](oracle.py) uses separate Python truth functions without importing Semantica. It shares the author's interpretation choices. The number-set baseline ignores order, operators, words and units. It is a diagnostic for why digits alone are insufficient, not a comparison with a competing legal product.

4. **Legal examples.** The [age table](results/election.svg) evaluates the source and first altered model from cea-s3 with citizenship and polling day held true. The [Rizzo comparison](results/dispute.svg) evaluates supplied alternatives on the same facts. [SCLB-100](results/sclb.svg) separates staged fixtures from synthetic comparisons on the remaining case topics. Each applicable stage must pass before publication. An absent stage contributes nothing to its denominator.

Inspect [one row per candidate](results/candidates.jsonl) or [aggregate results and interventions](results/summary.json). For example, display cases where number matching accepts an error.

```sh
python - <<'PY'
import json
with open('assurance/results/candidates.jsonl') as rows:
    print(next(r for r in map(json.loads, rows)
               if r['baseline_accepts'] and r['verdict'] == 'REFUTED'))
PY
```

## What can fail

- **Arithmetic.** [Lean](Oracle.lean) evaluates four subtraction predicates. Its executable packs their truth values into four bits per input triple. The actual exporter separately lowers the same declarations. SIR must agree at every point. The million comparisons represent four bounded grids, not a million legal matters. The two [bridge replays](../examples/lean-condition/) separately check one positive and one negative declaration without using the exporter to reconstruct the proof.
- **Witnesses.** Exhaustive enumeration and Z3 must agree with the expected verdict. Their refutation witnesses may differ. Each must belong to the set of distinguishing worlds computed by the truth functions. Every issued controlled certificate must replay. The two solver paths share SIR and are not fully independent.
- **Integrity.** For 40 boundary cases alter each of eight fields in turn, recompute the public digest, then require substantive rejection against the original source. The attack count covers these 320 edits only. The [SCLB checks](../benchmark_sclb/RESULTS.md) have separate denominators.
- **Fault injection.** [Four isolated copies](faults.py) each receive one edit. The unchanged package must pass every probe. Each edited package must fail exactly the targeted probe. Crashes, syntax errors and surviving faults fail the run.
- **Sensitivity.** Remove age 18 from the allowed worlds and the disputed boundary no longer distinguishes the readings. Add a contradictory assumption and no world remains. In the declared Rizzo fixture the two readings differ on bankruptcy. Each tested canon alone changes the default expression's outcome there. Removing the highest court node changes the post-decision selection. These checks exercise declared mechanics. They do not decide whether the premises are legally justified.
- **Scoring.** [Reporter tests](../tests/test_assurance.py) reject a missing or duplicate row, a failed replay, solver disagreement, always accepting, always abstaining, lost strict coverage and false acceptance. Run them with `python -m pytest tests/test_assurance.py -q` after installing the project's development dependencies and pytest.

## Update a release

Run `python -m assurance.run --update` after a code change. Read the printed changes and review `git diff -- README.md assurance/results`. The runner generates SVG directly from measured values, without design tools or downloaded assets. Refresh the [social images](social/) and commit them with the code, results, charts and README. CI recomputes without update permission. Use `git show <previous-tag>:assurance/results/summary.json` for a prior release. Do not compare scores across changed protocols without rerunning both versions on the same inputs.

A mismatch in a required truth value, certificate, witness or injected fault stops the run before publication. Record the counterexample and fix the implementation. Keep the first observed failure when a protocol correction is necessary. Change the protocol version when changing the grid, case mix, test expectations or scoring rules. The checks are deterministic, deliberately selected and interdependent. They cannot support a population error bound, unseen-law accuracy claim or estimate of professional benefit.

## Snapshot regeneration, 2026-12-13

The committed manifest dated from commit 31452f5 and predated Prompts 2 to 6, so a plain run stopped on snapshot drift (Prompt 7 finding M3). The snapshot was regenerated through `python -m assurance.run --update` on 2026-12-13. The change is provenance only. Every measured output (summary.json, provisions.json, candidates.jsonl), every chart, the roadmap, and the README block above match the previous snapshot byte for byte, and the result digests inside the manifest are unchanged. The manifest now records 99 input files against 88 before: 11 added, among them semantica/bundle.py, semantica/dependencies.py, semantica/review.py, and semantica/sensitivity.py, and 12 input hashes updated for files the programme changed. A plain `python -m assurance.run` now reports a match across all 15 artifacts.
