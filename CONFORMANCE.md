> Historical 0.1 record. Version 0.2 supersedes the earlier proof, cache and registry guarantees. See [migration and current limits](docs/INTEGRITY.md). No new protocol freeze is claimed.

# Conformance Report — Phase 5 (Consumers A, B, C; CI action; URN registry)

Consumers live under `conformance/`, outside the Semantica package.
Each is a standalone Lake project with its own `semantic/` bindings,
built and checked using ONLY the public surfaces: `semantica.api`,
`semantica.binding`, `semantica.workspace`, `semantica.registry`,
`semantica.parser` / `semantica.sir` for declared interpretations,
and the `semantica` CLI. Per-consumer evidence is in each
consumer's `results.json` (written by its `run_conformance.py`).

**Core-change rule: held.** No consumer required a change to
`semantica/` core code. The only core addition in this phase is
the Gap 11 registry itself (`semantica/registry.py`, a new module
with its own unit), which the mission assigned as platform work,
not as a consumer accommodation.

## Results summary

- Consumer A (legal, lease): 22/22 items passed
- Consumer B (Mathlib): 11/11 items passed
- Consumer C (science, dosing spec): 12/12 items passed
- Installed-package smoke (wheel, clean venv, outside the
  checkout): all 8 checks passed
- GitHub Action: YAML validated; its steps dry-run locally on
  Consumer A (doctor healthy, report shows both bindings VERIFIED)
- Full test suite: 397 passed, 1 skipped, 0 failed (398 collected;
  Phase 4 baseline was 384 passed in its environment)

## Consumer A — legal (residential lease)

Project: `conformance/consumer_a_legal` (Lake, v4.36.0)

- Installation: bindings validate through the installed wheel
  (smoke check); Lean routes run against the checkout, because
  the exporter binary is checkout-declared (PACKAGING.md)
- Existing declaration bound: `Lease.Rules.eligibleTenant`,
  `Lease.Status.rentObligated`, plus rent, deadline, and dose rules
- VERIFIED: route A grounded check, `eligibleTenant` exports to
  `age >= 18` and verifies against "A person must be at least
  18 years old."; rent floor `rent >= 1200`, notice deadline
  `days >= 30`, maintenance dose `dose <= 500` all VERIFIED
- REFUTED with counterexample: `age > 18` at `{"age": 18}`;
  `rent >= 1500` at `{"rent": 1200}`; `days >= 31` at
  `{"days": 30}`; `dose <= 450` at `{"dose": 500}`
- Custom type: `TenancyStatus` (active / gracePeriod /
  terminated; the grace period is the exception clause), route B
  adapter VERIFIED and route C native proof VERIFIED through the
  CLI workflow
- UNSUPPORTED: `Lease.Rules.totalRent` (Nat-valued money
  calculation) refused by the exporter, named reason, no verdict
- Competing interpretations: `age >= 18` vs `age >= 21` compared,
  AMBIGUOUS with distinguishing world `{"age": 18}`
- Envelope: replay passes; tampered envelope fails replay;
  changed source hash makes it stale naming `source_sha256`;
  unchanged inputs stay fresh
- Cross-project dependency: see the URN section below

## Consumer B — Mathlib (real dependency)

Project: `conformance/consumer_b_mathlib` (Lake, v4.36.0,
Mathlib pinned at tag `v4.36.0`, rev fc4f59e in the manifest)

- Mathlib verdict: REAL. `lake update` cloned Mathlib v4.36.0
  and `lake exe cache get` decompressed 9,116 prebuilt files
  from the local Mathlib cache; the project builds against the
  real Mathlib (1,254 jobs). No stand-in was used.
- Environment note: the cache step first failed because `/tmp`
  (a 512 MB tmpfs) was 100% full, which killed the linker with
  a bus error. Moving the work directory and `TMPDIR` onto the
  home filesystem fixed it. Recorded here because the failure
  looked like a toolchain failure and was not one.
- Existing declaration bound: `MathConsumer.Basic.atLeastTwo`
  and `MathConsumer.Even.doubleExists`
- VERIFIED: route A, `atLeastTwo` exports to `n >= 2` through
  the project's real Mathlib dependency environment and verifies
- REFUTED with counterexample: `n >= 3` at `{"n": 2}`
- Definition outside the SIR fragment via route C:
  `doubleExists` (unbounded existential) verified against
  Mathlib's `Even` by the native theorem
  `MathConsumer.Even.doubleExists_iff`, axioms []
- UNSUPPORTED: the same `doubleExists` on route A is refused,
  reason "constant Exists is outside the fragment"
- Competing interpretations: `n >= 2` vs `n >= 3`, AMBIGUOUS
  with distinguishing world `{"n": 2}`
- Envelope: replay, tamper detection, and staleness all pass
  (same runner items as Consumers A and C)

## Consumer C — science/engineering (dosing specification)

Project: `conformance/consumer_c_science` (Lake, v4.36.0)

- Existing declaration bound: `Spec.withinLimit`,
  `Spec.bandAllowed`
- VERIFIED: dose ceiling `dose <= 500` (milligrams) through
  route A; custom structure `Patient` and custom inductive
  `DoseBand` supported through a route B proof-carrying adapter
  (VERIFIED at its declared scope: milligrams, patients of at
  least 20 kg; the adapter names what it omits) and a route C
  native proof (VERIFIED)
- REFUTED with counterexample: `dose <= 450` at `{"dose": 500}`
- UNSUPPORTED: `Spec.doseInGrams` (Nat division) refused by
  the exporter with a named reason
- Competing interpretations: `dose <= 500` vs `dose <= 250`,
  AMBIGUOUS with distinguishing world `{"dose": 251}`
- Envelope: replay, tamper detection, and staleness all pass
- Exporter fragment note: a declaration written `dose ≤ 500`
  was refused ("structure projection outside the fragment")
  while the same proposition written `500 ≥ dose` exports.
  Both forms are the consumer's own code, so no core change
  was needed, but the asymmetry is a fragment sharp edge worth
  a future exporter fix on its own merits.
  **Fixed in Phase 6** (commit 8f7be1a): the cause was that
  `LE.le` and `LT.lt` are also structure projection functions
  (fields of the `LE` and `LT` classes), so the exporter's
  projection pre-check swallowed them before the comparison
  dispatch ran; `GE.ge` is a plain definition and never hit the
  clash. All four comparison constants now go straight to the
  dispatch. Regression tests in `tests/test_le_orientation.py`
  pin both orientations, over variables, structure projections,
  and Int, to identical SIR, and the fix was verified on the
  merged exporter under both v4.36.0 and v4.23.0.

## Reusable GitHub Action

`.github/actions/semantica-check/action.yml`: a composite action
with pinned inputs (`semantica-ref` default `v0.1.0`,
`project-dir`, `bindings-path`, `python-version`). It installs
the pinned Semantica release, runs `doctor`, `check --changed`,
and `report`, and uploads the three JSON outputs as an artifact.
The YAML parses and its steps were dry-run locally on Consumer
A: doctor reported healthy, and the report showed both workflow
bindings VERIFIED.

## Cross-project dependencies (Gap 11)

`semantica/registry.py` (protocol `semantica-registry/1`):

- URN form: `urn:semantica:<project>:<semantic-id>@<revision>`
- Resolution levels, kept distinct: identified, retrieved,
  meaning_declared, formally_linked, independently_verified,
  unresolved. `verified` is True only at the last level;
  retrieval alone never counts as verified (tested)
- Consumer C publishes a pinned local snapshot
  (`semantic/snapshot/`, written by `publish_snapshot.py`)
  whose dose-limit artifact carries a certificate envelope from
  a real SDK verification
- Consumer A depends on it: its `lease.maintenance-dose` binding
  lists `urn:semantica:science-spec:dose-limit@r1`, and its
  conformance run resolves that URN to
  `independently_verified` against Consumer C's snapshot
- Invalidation: bumping the snapshot revision to `r2` makes the
  pinned dependency stale, naming `snapshot_revision`; the newer
  revision is never substituted silently
- Registry unit tests: 14 passed (`tests/test_registry.py`)

## Known gap found by this phase (not a consumer accommodation)

`semantica check --changed` stores an envelope even when the
outcome is INSUFFICIENT or an operational failure, and a later
run then treats that envelope as fresh and skips re-verification.
Observed on Consumer B: a first run during a build failure
stored an INSUFFICIENT envelope; the next run skipped the
binding as fresh until the envelope was deleted by hand, after
which the same binding verified. Freeze-gate work should make
non-verified envelopes never count as fresh.
**Fixed in Phase 6** (commit c3d04c7): only envelopes in a
terminal state (`VERIFIED` or `REFUTED`) may be skipped as
fresh; every other stored state is re-verified, with
`non_verified_envelope` named among the changed inputs.
Regression tests in `tests/test_project_cli.py` reproduce the
Consumer B scenario end to end (build failure in a file that is
not a freshness input, then recovery to VERIFIED with no manual
envelope deletion) and pin the freshness behaviour of REFUTED.

## Commands

```
python -m pytest tests -q
python conformance/consumer_a_legal/run_conformance.py
python conformance/consumer_b_mathlib/run_conformance.py   # after lake update && lake exe cache get in that directory
python conformance/consumer_c_science/run_conformance.py
python conformance/consumer_c_science/publish_snapshot.py  # regenerates the snapshot
/tmp/<venv>/bin/python conformance/check_installed.py      # from a consumer directory, wheel installed in the venv
```
