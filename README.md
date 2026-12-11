<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
  <img alt="semantica" src="docs/brand/lockup-light.svg" height="44">
</picture>

**Verify what you mean.**

[![ci](https://github.com/richardsondx/semantica/actions/workflows/ci.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/ci.yml)
[![certificates](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml)
[![license](https://img.shields.io/github/license/richardsondx/semantica?color=111111&labelColor=111111)](LICENSE)
[![release](https://img.shields.io/github/v/release/richardsondx/semantica?color=111111&labelColor=111111)](https://github.com/richardsondx/semantica/releases)

Semantica checks whether a formal statement faithfully represents its source text.
Lean verifies reasoning. Semantica verifies the translation into it.

Source-grounded · Machine-verifiable · Model-agnostic · Reproducible

---

## Why Semantica?

A mathematical proof can be correct even when the statement it proves misrepresents its source. And a reported error in a source can be wrong even when every proof in the project is valid. Both failures live in the same place: the meaning of the statement, which no proof kernel checks.

Consider a real reported finding from the recent law formalizations. A regulation carries two timing conditions for a treatment: not within 5 days of slaughter, and not within 24 hours. A project reported these as a contradiction in the law.

Read plainly, the conditions are:

```
days ≥ 5  AND  hours ≥ 24
```

Both hold at once, at day 5 and hour 24. There is no contradiction. The finding was a misreading, and nothing in that pipeline could say so, because the claim was never put inside a system that could check it. Semantica checks the claim:

```
CLAIM:     "no case satisfies both conditions"
SEMANTICA: REFUTED
Witness:   days: 5, hours: 24
Both conditions hold in this case. The claimed contradiction does not exist.
```

The same kernel catches the errors in the other direction. A formalization that drops the "not" and encodes days ≤ 5:

```
SEMANTICA: REFUTED
Counterexample: days: 0, hours: 24
The model allows a case the source forbids.
```

A faithful formalization is VERIFIED on all 2,263 worlds in the declared domain. A genuinely contradictory pair of conditions (days ≥ 5 together with days < 5) is INCONSISTENT. The kernel computes each answer, so its clearing of the false contradiction carries weight: it catches real ones.

And where the law is open on purpose, Semantica stops. A rule that turns on risk factors "sufficient" to measure all material risks returns UNSUPPORTED. The word is open texture, placed there so judgement can operate. A checker that invents a meaning for it has stopped checking and started legislating.

Run all five checks:

```bash
python examples/hardest-case/run_hardest_case.py
```

The smallest case of the same failure is in the demo: a rule that says "at least 18 years old", formalized as `age > 18`, which excludes every 18-year-old the rule includes. `semantica demo` refutes it with the counterexample age 18, then verifies the corrected `age ≥ 18` and issues a certificate anyone can verify offline.

## Quickstart

```bash
pip install .
semantica demo
```

Run the built-in demonstration to see a rejected formalization, its counterexample, a corrected formalization and a verification certificate.

No API key required for the demonstration. No LLM is used anywhere in the verification path.

## Verification status

- 162 automated tests pass on every commit to main.
- A 32-entry benchmark corpus (benchmark/) tests the system against real statute texts, clauses quoted inside the lean-canadian-law corpus, and adversarial near misses. Expectations were committed before the first run; the baseline run and the final run are both in git history.
- An external audit in December 2026 reproduced live defects in the grounding rules (polarity inversions, silently dropped conditions, a Level 5 vacuity). Every reproduced defect was fixed with regression tests; the full response, including what remains open, is docs/criticisms/AUDIT-RESPONSE.md.
- Real .lean files can be checked with tools/lean_bridge.py: the file is type-checked by the real Lean kernel, one named definition is extracted, and its meaning is checked here. A Z3 cross-check of the kernel (tools/smt_crosscheck.py) found zero disagreements on 93 pairs.
- The tests include a falsification campaign: deleted exceptions, forged certificates, fabricated citations, and contradictory premises.
- Two independent audits by Gemini 4 Neon. The first result was FAIL. The second was PASS WITH FINDINGS. Both reports are in docs/.
- Every code finding from the audits was fixed and has a regression test.
- Certificates from the demo are verified offline in CI on every commit.
- The published criticisms of formalizing law in Lean are collected in docs/criticisms/, each with Semantica's verdict on itself: 19 answered, 8 partial, 6 open gaps. A third Neon audit of that register is pending an OpenRouter credit top-up.
- Not yet done: the kernel is not verified in Lean, and the 100-provision benchmark has not been run.

## Proof Lab

A visual test page for skeptical readers: [examples/proof-lab/proof-lab.html](examples/proof-lab/proof-lab.html). Fourteen cases generated by the kernel itself: ten faulty and correct formalizations, and four attacks on certificates. Regenerate it and the file must come out byte-identical. CI checks this on every commit.

```bash
python examples/proof-lab/generate_proof_lab.py
git diff --exit-code examples/proof-lab/proof-lab.html
```

## How it works

```
Natural language
       ↓
Semantic interpretation   (grounding rules, named as trusted premises)
       ↓
Proof-carrying representation   (Semantic Intermediate Representation)
       ↓
Deterministic verification   (exhaustive check over a declared finite domain)
       ↓
Verified certificate or counterexample
```

AI agents may propose interpretations and formalizations. The verification kernel checks their formal claims. The kernel does not trust the model that generated the certificate: turn off every LLM after a certificate is generated and the certificate still verifies.

## Usage

Create a source file:

```
A person must be at least 18 years old.
```

Generate a semantic representation:

```bash
semantica interpret source.txt
```

This writes `source.txt.sir.json` (the reference expression, its domain, the grounding rules used and the evidence spans) and prints a short summary. With `--json` it prints the same payload to stdout instead.

Verify a formalization:

```bash
semantica check source.txt model.lean
```

This writes the certificate to `certificate.json` by default; use `--output PATH` to change where it goes. With `--json` the full certificate is also printed to stdout.

Declare an assumption (an expression over the declared variables, using `≥ ≤ > < = ≠ ∧ ∨ ¬`, identifiers and integers):

```bash
semantica check source.txt model.lean --assume 'age ≥ 18'
```

Supply a competing interpretation; if it disagrees with the reference anywhere in the domain, the result is AMBIGUOUS rather than VERIFIED or REFUTED:

```bash
semantica check source.txt model.lean --competing competing.lean
```

Inspect the evidence, assumptions and certificate:

```bash
semantica explain certificate.json
```

Independently verify an existing certificate:

```bash
semantica verify certificate.json
```

Certificate verification requires no LLM and no external API.

Challenge a certificate with a counterexample or a competing interpretation:

```bash
semantica challenge certificate.json --counterexample '{"age": 18}'
semantica challenge certificate.json --model competing.lean
```

Initialize a project:

```bash
semantica init my-project
```

## Guarantees

Semantica is designed around the following properties. Each one is scoped to the declared evidence, domain and assumptions in the certificate:

- **Soundness:** Accepted formal claims follow from declared premises. If the kernel says VERIFIED, the candidate and the reference agree on every admissible world in the declared domain.
- **Traceability:** Semantic assertions reference their source spans and grounding rules.
- **Reproducibility:** Identical inputs produce identical verification results and identical certificate IDs.
- **Independence:** Certificates can be checked without the originating AI. The author's identity is excluded from the certificate hash and ignored by verification.
- **Preservation:** Verified translations retain their declared semantics; exceptions and thresholds are checked, and deleting one produces a counterexample.
- **Falsifiability:** Disagreements produce machine-checkable counterexamples.
- **Non-vacuity:** Inconsistent premises cannot silently produce successful certificates. Contradictory assumptions return INCONSISTENT.
- **Uncertainty preservation:** Unresolved ambiguity remains explicit and returns AMBIGUOUS, with a witness world.

Semantica distinguishes formal guarantees from empirical evidence and interpretive assumptions. A certificate establishes equivalence to a *declared reference interpretation*, under *declared grounding rules*. It does not establish absolute legislative intent. See [docs/SCOPE.md](docs/SCOPE.md) for exactly what is and is not claimed, and [docs/GUARANTEES.md](docs/GUARANTEES.md) for the formal statements.

## Verification states

- **VERIFIED** — Claim established under declared premises.
- **REFUTED** — A valid counterexample or contradiction exists.
- **AMBIGUOUS** — Admissible interpretations disagree; a witness world is given.
- **INSUFFICIENT** — Available evidence cannot establish the claim (for example, a missing or invalid source span).
- **INCONSISTENT** — Semantic premises are incompatible; they admit no world.
- **UNSUPPORTED** — Claim falls outside the supported fragment (for example, an undeclared variable).

An unresolved claim is never reported as verified. There is no probabilistic confidence score.

## Certification levels

- **0 Interpreted** — An LLM or a person proposes a meaning. The kernel also issues level 0 for a check that established nothing (UNSUPPORTED, INSUFFICIENT, INCONSISTENT).
- **1 Source grounded** — Semantic claims have traceable textual evidence. A pre-check status; the kernel does not issue certificates at this level.
- **2 Structurally verified** — Formal checks ran over declared clauses, scope and exceptions, and produced a definite REFUTED or AMBIGUOUS result with a witness.
- **3 Adversarially tested** — Independent agents challenge the interpretation. This is a property of the review process, recorded outside the kernel; the v0 kernel never asserts it.
- **4 Formally equivalent** — Mathematical equivalence to the reference semantic model is proven over the declared domain.
- **5 Robust interpretation** — The claim holds across the reference interpretation and every competing interpretation supplied with the check (`--competing`).

Even Level 5 remains relative to its evidence model and to the interpretations actually supplied.

## Supported fragment (v0)

Semantica 0.1 verifies a deliberately small, decidable fragment. Claims outside it return UNSUPPORTED rather than a guess:

Grounding matches whole clauses, never substrings. A source with anything beyond one supported clause shape returns UNSUPPORTED rather than a partial reading:

- **G1, numeric thresholds:** "<subject> must be <threshold> N years old", "<subject> must work <threshold> N hours per week", and "Overtime applies to hours worked <threshold> N hours per week", where <threshold> is "at least", "more than", "over", "beyond", "at most", "less than" or "under", checked over a declared finite range.
- **G2, accompaniment exceptions:** "A person under N shall not enter ... unless accompanied by a X or Y" as the entire source, checked over age and the named accompaniers.

Candidate formalizations may be Lean-style definitions, plain expressions (`age ≥ 18 ∨ parent ∨ guardian`), or SIR JSON. Full details in [docs/SCOPE.md](docs/SCOPE.md).

## Instructions for AI agents

When asked to interpret or formalize natural language:

1. Identify the original source and its scope.
2. Extract definitions, conditions, obligations, exceptions and dependencies.
3. Construct a semantic representation with source references: `semantica interpret`.
4. Declare every interpretive assumption, in full: `semantica check source.txt model.lean --assume 'age ≥ 18'` (expressions use `≥ ≤ > < = ≠ ∧ ∨ ¬`, identifiers and integers).
5. Generate the target formalization.
6. Run `semantica check source.txt model.lean`.
7. Inspect and resolve any counterexamples.
8. Run `semantica verify certificate.json` on the resulting certificate.
9. Report the verification state and any unresolved assumptions.

Agent rules:

- Never modify the original source to obtain a successful verification.
- Never remove a constraint merely to resolve a failed check.
- Never introduce an unstated assumption.
- Never treat agreement between AI models as proof.
- Never resolve ambiguity without supporting evidence.
- Never claim verification unless the kernel accepts the certificate.
- Stop and report unresolved limitations when further progress requires new evidence.

Use structured output for automated workflows:

```bash
semantica check source.txt model.lean --json
```

Exit codes are stable: 0 VERIFIED, 1 REFUTED or invalid certificate, 2 UNSUPPORTED or INSUFFICIENT or usage error, 3 AMBIGUOUS or INCONSISTENT.

## Commands

- `semantica demo` — Demonstrate the system
- `semantica init` — Initialize a project
- `semantica interpret` — Propose a semantic model
- `semantica check` — Check semantic claims
- `semantica explain` — Inspect results
- `semantica verify` — Verify a certificate offline
- `semantica challenge` — Submit a competing interpretation or counterexample
- `semantica --help` — Discover all capabilities

## Use cases

Full case files, each with its real status, are in [use-cases/](use-cases/). The flagship case is [Lean Canadian Law](use-cases/lean-canadian-law/README.md), with a pre-integration pilot run against verbatim provisions.

- Statutory interpretation
- Legal formalization in Lean
- Contract verification
- Scientific formalization
- Mathematical informalization
- Software specifications
- Engineering requirements
- Regulatory compliance
- Translation fidelity

## Trust model

Semantica does not guarantee absolute knowledge of intended human meaning.

It verifies explicitly defined semantic claims against declared evidence, assumptions and formal semantics.

Interpretation remains open to challenge. Certificates remain independently verifiable.

The trusted computing base is small: the kernel (`semantica/kernel.py`), the SIR semantics (`semantica/sir.py`), and the grounding rules named in each certificate (`semantica/grounding.py`). Legal interpretation rules belong in explicit, inspectable libraries outside the kernel, the way Mathlib sits outside Lean's kernel.

## The theoretical limit

Two possible worlds can share identical statutory text, identical precedent and identical evidence, yet differ in how an authority would resolve an unsettled question. A verifier that receives identical inputs cannot distinguish those worlds. Unconditional verification of intended meaning from incomplete evidence is therefore not achievable, and Semantica does not claim it.

What is achievable, and what Semantica certifies:

- Equivalence between formal representations: provable within the supported fragment.
- Preservation of specified constraints: provable.
- Existence of semantic counterexamples: provable, with a concrete witness.
- Existence of competing admissible interpretations: provable within the model.
- Compliance with encoded precedent: conditionally provable.
- Absolute legislative intention: not generally verifiable.
- Future judicial interpretation: not guaranteed.

The target is proof-carrying interpretation, with the gap between text and meaning treated as a first-class research object. The full research ledger is in [docs/RESEARCH.md](docs/RESEARCH.md).

## Research

The long-term objective is to minimize the assumptions required to establish semantic fidelity.

The project investigates:

- Formal theories of meaning
- Proof-carrying interpretations
- Semantic equivalence
- Counterexample discovery
- Ambiguity verification
- Source-grounded reasoning
- Formally verified semantic kernels
- Bilingual semantic triangulation (Canadian federal legislation is equally authoritative in English and French; the two versions are independent constraints on one meaning)

## Contributing

Find a sentence that Semantica interprets incorrectly.

Submit the source, the interpretation and a counterexample.

Every confirmed semantic failure becomes a permanent regression test. The current falsification suite lives in `tests/`; each test names the failure it guards.

```bash
pip install pytest
python -m pytest
```

## Author

**Richardson Dackam**, builder of Semantica.

- GitHub: https://github.com/richardsondx
- X: https://x.com/richardsondx
- LinkedIn: https://linkedin.com/in/richardsondx

## Citing the project

To cite Semantica, use:

```bibtex
@misc{semantica,
  author = {Dackam, Richardson},
  title = {Semantica: Proof-Carrying Semantic Verification for Natural Language},
  year = {2026},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/richardsondx/semantica}},
}
```

Cite the repository for the system. Cite a tagged release for a specific version. The repository also carries a [CITATION.cff](CITATION.cff) file, so GitHub's "Cite this repository" button produces the same reference.

## License

MIT. See [LICENSE](LICENSE).

---

A correct proof begins with a correct understanding of the statement.
