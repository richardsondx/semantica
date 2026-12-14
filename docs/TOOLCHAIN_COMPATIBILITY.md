# Toolchain Compatibility

Machine-readable matrix: `semantica/toolchains.json`
(schema `semantica-toolchains/1`). This document states the same
rows in prose. Only rows marked tested are claimed compatible.

| Toolchain | Role | Status |
| --- | --- | --- |
| `leanprover/lean4:v4.36.0` | Semantica root Lake package and Lean exporter | Tested |
| `leanprover/lean4:v4.36.0` | Consumer project (workspace bridge) | Tested |
| `leanprover/lean4:v4.23.0` | Lean exporter (per-toolchain variant build) | Tested |
| `leanprover/lean4:v4.23.0` | Consumer project (workspace bridge) | Tested, Nat/Int/Bool fragment |

## What tested means

- v4.36.0, Semantica side: the root Lake package builds on
  v4.36.0 (see `BUILD_NOTES.md`) and `lean/export` pins v4.36.0.
- v4.36.0, consumer side: the fixture consumer project under
  `tests/fixtures/consumer_project` (two modules, one importing
  the other, a custom namespace, no Mathlib) builds in its own
  Lake environment, and the workspace bridge exports its
  declaration through the exporter's `--module` mode and checks
  it through the public SDK (`tests/test_workspace_bridge.py`).
- v4.23.0, both sides: the exporter source is toolchain-portable.
  It carries its own exact rational type (`QRat` in
  `lean/export/Main.lean`) instead of Lean's core `Rat`. The
  ported exporter builds under v4.23.0 and under v4.36.0. The
  workspace bridge builds a per-toolchain exporter variant,
  because olean files are toolchain-specific: a v4.36.0 exporter
  cannot read a v4.23.0 consumer's modules. The v4.23.0 fixture
  consumer project under `tests/fixtures/consumer_project_423`
  verifies end to end (`tests/test_workspace_bridge_423.py`).
  Full evidence: `TC423_REPORT.md`.

## The v4.23.0 limit, stated plainly

v4.23.0 is tested for the Nat/Int/Bool fragment only.

Lean's core `Rat` (`Init.Data.Rat`) does not exist in v4.23.0;
the only `Rat` there is the unrelated `Std.Internal.Rat`, with
no `OfNat` or division instances in scope by default. A
v4.23.0 consumer therefore cannot write core-Rat literals at
all: `def probeRat : Rat := 1` fails on v4.23.0 with
"failed to synthesize OfNat Rat 1" and is accepted on
v4.36.0. Rat-typed consumer declarations fail at the
consumer's own build on v4.23.0. They never reach a semantic
verdict, and the bridge never issues a wrong one for them.

Domain rationals on v4.23.0 live in consumer-owned types
(CaLaw's `Amount` is one). Those types are outside the tested
fragment unless a proof-carrying adapter (route B) covers them.

The Semantica root Lake package itself still pins v4.36.0.
Only the exporter and the consumer route are claimed tested
on v4.23.0.

## Unsupported toolchains

A consumer project whose `lean-toolchain` has no tested row in
the matrix makes the workspace bridge return an explicit
`unsupported` result naming the toolchain and the tested set.
The bridge never substitutes a different toolchain silently,
and an unsupported toolchain never produces a semantic verdict.

Certificates and certificate envelopes record the exact
toolchain used. A result produced under one toolchain does not
transfer its status to another toolchain: the envelope
freshness check treats a toolchain change as a stale input.
