# Installing 0.2.0

Use Python 3.10 or later in a virtual environment. Python 3.10 needs tomli, which the package declares. Clone the intended revision, start at its root and run the following in the same shell.

~~~bash
export SEMANTICA_CHECKOUT="$PWD"
python -m pip install build
python -m build --outdir /tmp/semantica-dist
python -m pip install /tmp/semantica-dist/semantica-0.2.0-py3-none-any.whl
semantica demo
~~~

To test the source distribution, install /tmp/semantica-dist/semantica-0.2.0.tar.gz in a second clean environment. Pin compatible extension packages to Semantica 0.2 or later within their tested range. Do not assume compatibility with the two earlier 0.1.0 builds.

The wheel includes the SDK, binding schema, toolchain matrix and Lean proof checker template. B/C use the consumer's trusted Lake workspace and Elan. Route A additionally needs the matching Semantica checkout with a writable lean/export package. Set SEMANTICA_CHECKOUT to its absolute path before starting Python. Without that setting an editable installation uses its own checkout. An ordinary wheel cannot infer the path of a sibling repository. Check the returned workspace status before decoding SIR. The root Lake library provides version and verdict types. It does not re-export the Lean kernel.

Install matching Lean toolchains and fetch project dependencies ahead of offline replay. Lake builds may download missing packages. Research corpora, rules/readings and optional benchmarks remain checkout resources. See [the quickstart](README.md#quickstart) and [migration guide](docs/INTEGRITY.md).
