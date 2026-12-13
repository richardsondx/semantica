# Contributing

## The contribution this project values most

Find a sentence that Semantica interprets incorrectly. Submit the
source, the interpretation and a counterexample, using the "Semantic
failure" issue template. Every confirmed failure becomes a permanent
regression test.

## Extend Semantica to other jurisdictions

Maintain jurisdiction-specific law and language support in an independent
repository. See the [extension guide](docs/JURISDICTIONS.md) and
[copyable Steward prompt](README.md#extend-semantica-to-other-jurisdictions).
The statute and rule pack instructions below cover contributions to the
Canadian reference implementation. Shared engine fixes are welcome.

## Running the tests

```bash
pip install pytest .
python -m pytest
```

All tests must pass. The suite includes the falsification campaign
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

## Contributing statutes, rules, and traps

Three routes, split by what you bring.

**Lawyers and readers of statutes: traps and classifications.**
Submit a deceptive sentence, an ambiguous English and French
pair, or an open-textured failure case to `traps/` as one small
JSON file per trap, with the expected verdict and why. No code.
The format is in `traps/README.md`, and
`tests/test_community_traps.py` runs every trap on every pull
request. Classifying provisions in benchmark100 as
deterministic, mixed, or open-textured is the same kind of
contribution: it needs legal reading, not programming.

**Engineers: rule packs and statute files.** A grounding rule
goes in `rules/` as a declarative JSON pack that declares its
premise, its positive examples, its negative traps, and its
mutations (`rules/SCHEMA.md` for the YAML example format,
`semantica/rulepacks.py` for the JSON pack schema and runner).
A formalized section goes in `statutes/` as a small Lean file
importing `LawLib`, with a `.meta.json` file beside it holding
the official source URI, the verbatim English and French text,
the attested validity window, and the Lean symbol
(`statutes/README.md`).

**The zero-trust CI gate.** No contribution is trusted because
of who sent it. Every pull request passes the same checks:
Lean compiles every LawLib and statute file with zero `sorry`
and no unapproved axioms; every grounded statute matches its
source through the elaboration bridge and `semantica check`,
and its certificate verifies offline with no network and no
model; every trap in `traps/` and every rule pack in `rules/`
still returns its expected verdict. A change that makes a trap
ground, or a vague sentence verify, fails the build.
