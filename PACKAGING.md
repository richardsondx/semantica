# Packaging — Phase 4 (Gap 9)

Built artifacts, installed into clean venvs OUTSIDE the checkout,
and exercised through the installed package only. The check script
is `tools/check_installed_package.py` in this repository; it runs
four operations (SDK import and verify, binding validation,
extension registry, envelope replay) plus the exporter-absence
check, from a working directory outside the checkout.

## Commands run

```
python -m build --outdir /tmp/semantica-dist
python3 -m venv /tmp/semantica-clean-venv
/tmp/semantica-clean-venv/bin/pip install /tmp/semantica-dist/semantica-0.1.0-py3-none-any.whl
python3 -m venv /tmp/semantica-sdist-venv
/tmp/semantica-sdist-venv/bin/pip install /tmp/semantica-dist/semantica-0.1.0.tar.gz
cd /tmp/semantica-packaging-check   # outside the checkout
/tmp/semantica-clean-venv/bin/python check_installed_package.py
/tmp/semantica-sdist-venv/bin/python check_installed_package.py
/tmp/semantica-clean-venv/bin/semantica doctor emptyproj --json
```

## Outcomes (verbatim)

Wheel install, exit 0:

```
PASS sdk-import-and-verify: protocol semantica-sdk/1, verify() -> VERIFIED
PASS binding-validation: route B binding with adapter declaration validates
PASS extension-registry: registered explicitly; forged verdict rejected
PASS envelope-replay: envelope replays; tampered envelope fails replay
PASS exporter-explicit-failure: resolve_declaration fails explicitly, naming /tmp/semantica-clean-venv/lib/python3.12/site-packages/lean/export/.lake/build/bin/semantica_export
{"all_passed": true, "failures": []}
```

Sdist install, exit 0: the same five PASS lines, with the
exporter path under `/tmp/semantica-sdist-venv/...`.

Installed CLI on an empty project directory, exit 2, with every
problem named: no lean-toolchain file, no Lake configuration, no
semantica.toml. The toolchain matrix loaded from the installed
package (schema `semantica-toolchains/1`, tested consumer
toolchain `leanprover/lean4:v4.36.0`).

## Fixes made for the installed package

- `semantica/toolchains.json` was missing from the built wheel:
  `semantica.workspace` and `semantica.project` read it at runtime,
  so every installed-package doctor and workspace call failed on a
  checkout-relative assumption. Fixed by adding
  `[tool.setuptools.package-data] semantica = ["*.json"]` to
  `pyproject.toml`. The rebuilt wheel contains
  `semantica/toolchains.json`.
- The Lean exporter binary stays checkout-declared, as permitted:
  it is built from the checkout's `lean/export` package and is not
  bundled. `semantica.workspace.exporter_location()` reports the
  expected location, and `resolve_declaration` now fails
  explicitly, naming the expected `semantica_export` path, instead
  of the previous bare "the Lean exporter is unavailable".

## Known remaining checkout-relative resources (not needed by the
four operations above)

- `semantica/readings.py` loads `rules/readings/*.json` relative to
  the checkout; an installed package without the checkout returns
  no readings registry. Grounding through `semantica.api` does not
  depend on it for the checked operations.
- `semantica.binding.schema_path()` points at the checkout's
  `schemas/binding.schema.json`; validation itself is pure Python
  in `semantica.binding` and works installed.
- Benchmarks, research datasets, and demo sites remain checkout
  content, not runtime dependencies.
