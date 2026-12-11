# Contributing

## The contribution this project values most

Find a sentence that Semantica interprets incorrectly. Submit the
source, the interpretation and a counterexample, using the "Semantic
failure" issue template. Every confirmed failure becomes a permanent
regression test.

## Running the tests

```bash
pip install pytest .
python -m pytest
```

All 59 tests must pass. The suite includes the falsification campaign
and the regression tests from both independent audits in `docs/`.

## Ground rules

- The kernel stays small and dependency-free. A change that adds a
  runtime dependency needs a strong reason and the dependency-review
  workflow must pass.
- Grounding rules are trusted premises. A new rule needs a name, a
  plain-language description, the premise it asks readers to accept,
  and tests that show both what it grounds and what it refuses.
- Never widen a claim to make a test pass. If a source falls outside
  the supported fragment, the correct result is UNSUPPORTED.
- Certificates must stay verifiable by the code in this repository
  alone: no network, no model, no external service.
- Plain language in docs and commit messages. Say what changed and
  what proves it.

## Pull requests

Run the full suite and the Proof Lab regeneration check before opening
a pull request:

```bash
python -m pytest
python examples/proof-lab/generate_proof_lab.py
git diff --exit-code examples/proof-lab/proof-lab.html
```
