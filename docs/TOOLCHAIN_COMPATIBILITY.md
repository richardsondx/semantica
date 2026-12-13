# Toolchain Compatibility

Machine-readable matrix: `semantica/toolchains.json`
(schema `semantica-toolchains/1`). This document states the same
rows in prose. Only rows marked tested are claimed compatible.

| Toolchain | Role | Status |
| --- | --- | --- |
| `leanprover/lean4:v4.36.0` | Semantica root Lake package and Lean exporter | Tested |
| `leanprover/lean4:v4.36.0` | Consumer project (workspace bridge) | Tested |
| `leanprover/lean4:v4.23.0` | Consumer project (workspace bridge) | Not yet verified |

## What tested means

- v4.36.0, Semantica side: the root Lake package builds on
  v4.36.0 (see `BUILD_NOTES.md`) and `lean/export` pins v4.36.0.
- v4.36.0, consumer side: the fixture consumer project under
  `tests/fixtures/consumer_project` (two modules, one importing
  the other, a custom namespace, no Mathlib) builds in its own
  Lake environment, and the workspace bridge exports its
  declaration through the exporter's `--module` mode and checks
  it through the public SDK (`tests/test_workspace_bridge.py`).

## The v4.23.0 limit, stated plainly

There is no verified v4.23.0 consumer route yet. The exporter
binary is built against v4.36.0 and uses `Rat`; the v4.23.0
toolchain installed in this environment lacks a compatible
`Rat` for the exporter build, and no version-specific exporter
build exists yet. Lean Canadian Law pins v4.23.0, so this is
the top remaining toolchain gap. Nothing in this repository
claims v4.23.0 compatibility.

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
