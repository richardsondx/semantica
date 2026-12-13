<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
  <img alt="semantica" src="docs/brand/lockup-light.svg" height="44">
</picture>

**Verify what you mean.**

[![ci](https://github.com/richardsondx/semantica/actions/workflows/ci.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/ci.yml)
[![certificates](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml)
[![license](https://img.shields.io/github/license/richardsondx/semantica?color=111111&labelColor=111111)](LICENSE)
[![release](https://img.shields.io/github/v/release/richardsondx/semantica?color=111111&labelColor=111111)](https://github.com/richardsondx/semantica/releases)

**Lean made mathematical reasoning machine-checkable. Semantica aims to do the same for semantic reasoning.**

**Lean verifies your reasoning. Semantica verifies your declared meaning.**

Semantica is an open, extensible framework for connecting natural language to formal definitions, verifying declared interpretations, and exposing disagreements through machine-checkable evidence.

Source-grounded · Machine-verifiable · Model-agnostic · Reproducible

---

## What is Semantica?

Semantica checks whether a formal statement faithfully represents its source text, for a small declared fragment: numeric thresholds and boolean conditions over a finite domain. Lean verifies reasoning. Within that fragment, Semantica verifies the translation into it.

A project attaches a binding to an existing Lean declaration. The binding names the declaration, the source text, the declared interpretation, and the exact scope of the claim. Semantica then checks the declaration against that interpretation inside the project Lake workspace, and issues a certificate envelope that a third party can replay offline. The full field list lives in [docs/BINDINGS.md](docs/BINDINGS.md).

Three verification routes cover three kinds of declaration:

- Route A extracts a supported declaration to SIR automatically and compares it with the declared interpretation.
- Route B checks a proof-carrying adapter that maps a project type to a supported representation. The certificate covers the preserved property the adapter proves, at its declared scope.
- Route C checks a native Lean theorem that states the reference meaning and proves its relation to the declaration.

Checks return VERIFIED, REFUTED with a concrete counterexample, AMBIGUOUS with a distinguishing world, or an explicit refusal. The 13 result dimensions stay separate in every report. A formal correspondence result leaves dimensions such as independent review and dependency closure marked as unchecked until something establishes them.

## Scope, stated up front

Supported today:

- English age and hours thresholds stated as whole clauses (rules G1-at-least, G1-more-than, G1-at-most, G1-less-than), the accompaniment exception rule (G2-accompaniment), "is N years of age or older" (G3-age-or-older), "has attained the age of N years" (G4-attained-age), and the French "a N ans ou plus" (G3FR-ans-ou-plus), with a small declared set of opaque side conditions (citizen, on_polling_day, before_taxation_year_end, resident_of_canada)
- Candidate models as Lean-style definitions, plain expressions, or SIR JSON, with flipped comparators (18 ≤ age), deontic wrappers (must, may, must_not), exception expressions (R unless E), and prioritized decision lists whose first matching guard decides the outcome, so an exception can invert a default rather than only suspend it
- Offline certificate verification: a certificate re-grounds its source, re-parses its models, and re-runs the kernel before it is believed. A certificate may also carry an attested validity window and an official source URI, covered by its hash and format-checked at verification; those two fields are attested metadata, labelled as such, because the kernel derives meaning from text and cannot derive when a provision was in force

Not supported, and refused as UNSUPPORTED rather than approximated:

- General prose. Most real statutory text is refused; the measured coverage is in the evaluation section below
- On the textual Lean path, quantifiers, if/then/else, and structures in a .lean body are outside the fragment. Arithmetic terms are inside it: products, sums, differences, and min/max over variables and exact rational constants, compared term against term. The elaboration path (tools/lean_bridge.py, check_lean_model_elaborated) lowers those constructs from the term Lean itself elaborated: helper definitions unfolded, let bindings substituted, conditionals case-split, linear arithmetic normalized, structure projections named, bounded Nat quantifiers expanded. Higher-order and non-linear constructs remain outside, and are reported by name
- Grounding of permission or negated sources, statutory priority and canons of construction, precedent, amendment versioning

Full detail: [docs/SCOPE.md](docs/SCOPE.md).

## Why Semantica?

The smallest case shows the gap. A rule says a person must be at least 18 years old. A formalization writes the condition as `age > 18`. Lean accepts the definition and proves properties about it. The definition still excludes every 18-year-old, and the rule includes them.

Semantica compares the declaration with the declared interpretation `age >= 18`:

```
SEMANTICA: REFUTED
Counterexample: age: 18
The formalization excludes a case the interpretation includes.
```

The corrected formalization, `age >= 18`, verifies against the same interpretation on every world in the declared domain. The check runs on the declaration a project already has. The project keeps its definitions and gains a recorded link between each definition and its declared meaning.

A mathematical proof can be correct even when the statement it proves misrepresents its source. And a reported error in a source can be wrong even when every proof in the project is valid. Both failures live in the same place: the meaning of the statement, which no proof kernel checks.

Consider a real reported finding from the recent law formalizations. A regulation carries two timing conditions for a treatment: not within 5 days of slaughter, and not within 24 hours. A project reported these as a contradiction in the law.

Read plainly, the conditions are:

```
days ≥ 5  AND  hours ≥ 24
```

Both hold at once, at day 5 and hour 24. There is no contradiction. The finding was a misreading, and nothing in that pipeline could say so, because the claim was never put inside a system that could check it.

One disclosure about this example: Semantica cannot ground that regulation's English text today. The script says so itself, as its check 0, and the reference expression above is a declared premise, written by hand in the script. What the kernel then checks, it checks for real:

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

Run all six checks:

```bash
python examples/hardest-case/run_hardest_case.py
```

A decided case, end to end: in Rizzo & Rizzo Shoes Ltd. (Re), [1998] 1 S.C.R. 27, two courts read "terminated by an employer" two ways. On the bare phrase Semantica returns AMBIGUOUS and exhibits the bankruptcy world the courts divided on. With the Act's exclusion list and Ontario's remedial construction directive carried as a declared context, two declared canons select the Supreme Court's reading. With the precedent graph added, the same phrase is AMBIGUOUS at a 1996 query date and resolved at 1998, the Court of Appeal reading REFUTED at the same bankruptcy world. Every stage is a certificate that verifies offline, with the context hashes, canon premises, and authority chain pinned inside it:

```bash
python examples/rizzo-1998/run_rizzo.py
```

The same machinery, a second case, no new code: Bell ExpressVu Limited Partnership v. Rex, 2002 SCC 42, where "authorization from a lawful distributor" divided the British Columbia Court of Appeal and the Supreme Court over grey-market satellite signals. The readings are a registry file, the context and precedent graph are data in the example's directory, and a test enforces that no part of the case lives in the kernel, context, authority, or canon code. The canons quantify over scope predicates declared on each context, so the second case needed exactly one general rule the first had not: when the filter canons reject every competing reading, the one survivor is the selection.

```bash
python examples/bell-expressvu-2002/run_bell.py
```

## The Canadian Legal Benchmark (SCLB-100)

`benchmark_sclb/` frames the next question: does the machinery generalize across Canadian law, under benchmark discipline rather than as a pile of demonstrations? One hundred Supreme Court of Canada cases across 10 categories of semantic reasoning, split 2 regression controls, 18 development, 20 validation, and 60 frozen holdout. Splits and expected regimes were pre-registered before any case was populated, the holdout entries are pinned by SHA-256 in a lock file that CI verifies, and a test enforces zero case names in the kernel, context, authority, canon, and certificate code. Fifteen cases are populated today (the two audited controls, one further audited dev case, five scoped dev models, seven refusal cases) and pass every applicable stage of the four-stage evaluator, with 0 false verifications and 0 invalid certificates accepted; the other 85 entries are marked awaiting a historical text audit, and nothing about them is claimed. The dev split drove five general layers, none of them case-shaped: bilingual shared meaning for the equally authoritative English and French versions, an explicit canon priority order with strict penal construction as a fallback only, non-retroactivity as a temporal rule over declared dates, tier 5 constitutional invalidation with replay, and DocumentContext, which gives contracts the same hash guarantees as statutes. The 3-arm comparison harness (AI alone, AI + Lean, AI + Semantica, with exact McNemar statistics) has run live twice at pilot scale. The first run (the v1 harness, 4 readings cases) scored AI alone 2 of 4, AI + Lean 1 of 4, AI + Semantica 0 of 4, because the model declined the formal part in all four cases, stating the prompt never specified the expression syntax. The harness was then fixed (full context in every prompt, the syntax taught, a deterministic scorer running the real Lean type-check and the real certificate verifier), and the v2 run over 6 cases (4 resolvable plus the Oakes and Vavilov refusal cases) scored AI alone 5 of 6, AI + Lean 3 of 6 with 1 false verification, AI + Semantica 3 of 6 with 0 false verifications. Register entry 14 records both runs, including the scorer's strict treatment of correct abstentions on the refusal cases.

```bash
python benchmark_sclb/run_sclb.py
```

The smallest case of the same failure is in the demo: a rule that says "at least 18 years old", formalized as `must(age > 18)`, which excludes every 18-year-old the rule includes. `semantica demo` refutes it with the counterexample age 18, then verifies the corrected `must(age ≥ 18)` and issues a certificate anyone can verify offline.

## Quickstart

Five minutes, from outside this repository. The first check runs against a Lean project you already have.

Step 1: build and install the wheel.

```bash
python -m pip install build
python -m build --outdir /tmp/semantica-dist
pip install /tmp/semantica-dist/semantica-0.1.0-py3-none-any.whl
```

Step 2: initialize your Lean project as a Semantica project.

```bash
cd my-lean-project
semantica init . --project-id my-project
semantica doctor . --json
```

`init` writes `semantica.toml` and a `semantic/` folder with a bindings manifest, a sources folder, and an envelopes folder. `doctor` reports the project toolchain, the Lake configuration, and the protocol versions, and names any mismatch.

Step 3: add one binding. Create `semantic/sources/age-rule.txt` with your source sentence, and add a route A entry to `semantic/bindings-route-a.json`:

```json
{
  "protocol": "semantica-binding/1",
  "semantic_id": "my-project.eligibility",
  "project_id": "my-project",
  "project_revision": "r1",
  "lean_module": "MyProject.Rules",
  "declaration": "MyProject.Rules.eligible",
  "sources": [{"source_id": "age-rule", "revision": "1", "language": "en"}],
  "interpretation_bundle_id": "eligibility-bundle",
  "route": "A",
  "reference_representation": "age >= 18",
  "variable_mapping": {"age": "age"},
  "expected_scope": "age eligibility only"
}
```

Step 4: run one check through the SDK.

```python
from semantica.api import SemanticProject
from semantica.binding import load_bindings
from semantica.parser import parse_expression
from semantica.sir import Expr, int_domain
from semantica.workspace import resolve_declaration

project = SemanticProject.open(".")
binding = load_bindings("semantic/bindings-route-a.json")[0]
resolved = resolve_declaration(".", binding.lean_module, binding.declaration)
candidate = Expr.from_json(resolved.sir)
result = project.verify_expressions(
    parse_expression(binding.reference_representation),
    candidate, int_domain("age", 0, 150))
print(result.state)
```

A correct declaration prints VERIFIED. A declaration that states `age > 18` prints REFUTED and carries the counterexample age 18. Lean-side verification through the workspace bridge needs the Semantica checkout beside the wheel, because the wheel does not bundle the Lean exporter. [PACKAGING.md](PACKAGING.md) states the exact split.

The built-in demonstration needs no Lean project:

```bash
pip install .
semantica demo
```

Run it to see a rejected formalization, its counterexample, a corrected formalization and a verification certificate.

No API key required for the demonstration. No LLM is used anywhere in the verification path.

## Integrate into your project

Integration adds files beside your Lean code. Your existing definitions stay as they are.

1. Run `semantica init` inside your project and check the result with `semantica doctor`.
2. Write one binding per declaration you want checked. [docs/BINDINGS.md](docs/BINDINGS.md) explains every field, the three routes, and the two manifests a project keeps.
3. Pin each source text under `semantic/sources/` and name its revision in the binding.
4. Check route A bindings through the SDK workspace bridge, as the quickstart shows. Check route B and route C bindings with the project workflow: `semantica discover` lists them, `semantica check --changed` verifies the bindings whose inputs changed, and `semantica report` prints the 13 dimensions for each binding as JSON.
5. Store the certificate envelopes the checks produce. An envelope replays offline, and a changed source, interpretation, declaration, or toolchain marks it stale with the changed input named.

Toolchain support today: Lean v4.36.0 for the root package, the exporter, and consumer projects. Lean v4.23.0 works for consumer projects over the Nat, Int, and Bool fragment. The v4.23.0 toolchain has no core `Rat` for consumer literals, and the matrix names that limit. Any other toolchain receives an explicit unsupported reply from the bridge. Full detail: [docs/TOOLCHAIN_COMPATIBILITY.md](docs/TOOLCHAIN_COMPATIBILITY.md).

## Extend Semantica

A domain extension is a separate package that implements the public extension protocol. It lives in your repository and registers its providers explicitly in your project. Semantica core stays unchanged.

The protocol offers eight interfaces: source providers, grounding providers, type adapters, interpretation policies, authority providers, dependency resolvers, verification backends, and reporters. [docs/EXTENSION_AUTHORING.md](docs/EXTENSION_AUTHORING.md) gives each interface, its method signatures, the data types it returns, and a minimal working example.

Two rules hold for every extension. A provider proposes interpretations, evidence, or proof artifacts. The trusted kernel decides verdicts, and extension output that carries a verdict is rejected at collection time. A new domain, a new language, or a new type system enters through an extension. It never enters through a change to Semantica core.

## Architecture

- Core: the kernel (`semantica/kernel.py`), the SIR semantics (`semantica/sir.py`), and the grounding rules named in each certificate. The core holds no domain logic for any single field.
- SDK: `semantica.api` (`semantica-sdk/1`). It wraps the trusted kernel and certificate paths and returns results with the 13 verification dimensions kept separate.
- Bindings and envelopes: the binding protocol (`semantica-binding/1`) links declarations to interpretations, and the certificate envelope (`semantica-certificate-envelope/1`) carries each result with its hashes, scope, and assumptions. Schemas live in `schemas/`.
- Workspace bridge: `semantica.workspace` resolves a declaration inside the consumer Lake workspace and runs the exporter against the consumer build. It builds one exporter variant per toolchain, because compiled Lean artifacts belong to one toolchain each.
- Adapters: route B adapters and route C native proofs let a project connect its own types and statements to the verification paths. The adapter code and proofs live in the consumer project.
- Evidence: sources, provenance, interpretation bundles, premises, and dependency graphs travel with each certificate. The cross-project registry (`semantica-registry/1`) resolves URN references to pinned snapshots and keeps retrieval apart from verification.
- Backends: the exhaustive kernel decides every verdict. The SMT backend cross-checks, and a REFUTED verdict from that path rests on a witness replayed through direct evaluation.
- LawLib: an optional Lean library of legal primitives inside this repository. Projects outside law use Semantica without it.

## Built with Semantica

Four independent consumer projects passed the conformance suite against the frozen protocol. Each consumer used public surfaces only. Full evidence: [CONFORMANCE.md](CONFORMANCE.md).

- Consumer A, a residential lease project with obligations, a deadline, a money rule, and an exception clause: 22 of 22 items passed.
- Consumer B, a project with a real Mathlib dependency: 11 of 11 items passed. It covers a definition outside the SIR fragment through a route C native proof.
- Consumer C, a dosing specification with quantities, units, and a custom structure: 12 of 12 items passed.
- Consumer D, a makerspace equipment booking domain built by an independent agent from the public documentation and examples, with the protocol frozen: 12 of 12 items passed, and the Semantica tree stayed byte-identical during the run.
- Lean Canadian Law: integration in progress. Its toolchain, Lean v4.23.0, is a tested consumer toolchain for the Nat, Int, and Bool fragment. Its `Amount` and `Cond` evaluators sit outside the exporter fragment today and will enter through route B adapters owned by that project.

## Prompts for AI agents

Each prompt below is self-contained. Paste one into a coding agent that has access to your project and to a Semantica checkout or wheel.

### Integrate Semantica into my existing Lean project.

> Integrate Semantica into this Lean project. Use only the public surfaces: the `semantica.api` SDK, the binding protocol in docs/BINDINGS.md, the workspace bridge, and the `semantica` CLI. Run `semantica init` and `semantica doctor` first. Pick one existing declaration, pin its source text under `semantic/sources/`, and write one binding for it with an exact expected scope. Check the binding and report the state, the 13 dimensions, and any counterexample. Keep my existing definitions unchanged. A domain need never justifies a change to Semantica core. If the public surfaces cannot express a check, report the gap with a minimal example and stop that check.

### Build a custom semantic extension for my domain.

> Build a semantic extension for my domain as a separate package in my repository. Follow docs/EXTENSION_AUTHORING.md. Implement only the provider interfaces my domain needs, register them explicitly with descriptors that declare protocol `semantica-extension/1` and the exact capabilities used, and pin every source revision with a content hash. Providers propose interpretations, evidence, and proof artifacts. The trusted kernel decides verdicts, so return no verdict from any provider. Keep all domain logic in my package. A change to Semantica core means the design is wrong. Report the gap instead, with a minimal example.

### Challenge an existing semantic interpretation.

> Challenge the semantic interpretation in this binding. Read the binding, its pinned source text, and its certificate envelope. State an alternative interpretation as a declared reference, with its own evidence spans and assumptions. Run the comparison through the public SDK and report the result: VERIFIED, REFUTED with the counterexample, AMBIGUOUS with the distinguishing world, or a refusal with its named reason. Replay the envelope and report whether it still matches its inputs. Change no source text and no formalization during the challenge. A disagreement stands as a finding until adjudication against the source settles it.

## Evaluation and reproducibility

- **415 automated tests** in the suite; **415 of them run in CI** on Python 3.10 to 3.12 on every commit. CI installs Lean via elan, so the Lean bridge tests and the Lean kernel model tests run there too.
- Property fuzzing (Hypothesis) and the SMT backend tests run in CI. CI also runs the Z3 cross-check tool against the kernel: 93 model pairs, 0 disagreements.
- The kernel's decision procedure is modelled in Lean 4 (lean/SemanticaKernel.lean) over the full SIR core, modality and decision lists included, with soundness, counterexample validity, and non-vacuity proved inside Lean's own kernel, no `sorry`. The Python code itself is not verified; the model is the design, proved.
- Curated benchmark (benchmark/): 32 of 32 entries pass. 13 entries ground, 19 are adversarial refusals, and 20 faulty mutations are all refuted. Expectations were committed before the first run; the baseline run and the final run are both in git history.
- Blind statutory benchmark (benchmark100/): 139 real Canadian federal provisions, each with a GROUND or REFUSE prediction written from reading the text and committed before the run. Result: 2 of 139 grounded (coverage, after the stage 1 rule growth), 137 refused, 138 of 139 predictions correct against the frozen pre-registered set, 0 false accepts, 6 of 6 mutations on the grounded provisions refuted. The grounded provisions are the Canada Elections Act s. 3 (English; its French text grounds to the identical reference) and Canada Pension Plan s. 44(1)(d)(i)(A), grounded since stage 1 added the "has reached N years of age" form.
- Canadian law pilot (use-cases/lean-canadian-law/): 2 of 5 real provisions grounded (the Elections Act in English and French); 3 of 5 refused.
- A README sync test (tests/test_readme_sync.py) runs in CI and fails the build if the numbers on this page drift from the register, the grounding rules, or the collected test counts.

## Independent audits

Two external audits of this repository were run in December 2026, plus two judge passes by Gemini 4 Neon (first result FAIL, second PASS WITH FINDINGS). Every reproduced defect was fixed with regression tests. The audit responses, including what remains open, are [docs/criticisms/AUDIT-RESPONSE.md](docs/criticisms/AUDIT-RESPONSE.md) and the judge reports in docs/. The published criticisms of formalizing law in Lean are collected in [docs/criticisms/REGISTER.md](docs/criticisms/REGISTER.md), each with Semantica's verdict on itself: 21 answered, 16 partial, 0 open gaps.

Compositional grounding (rule C1, semantica/compositional.py) exists beside the strict rules: it grounds clause by clause with span-pinned Opaque predicates for the parts it cannot ground, carries any ungrounded remainder of a clause as Opaque instead of dropping it, and refuses provisions carrying a printed open-texture blocker term (reasonable, adequate, sufficient, satisfied that, fraudulent, infirmity, and more) or conflicting modalities. Declared phrase maps (semantica/phrase_maps.py) standardize predicate names, blank rule heads and subjects as scaffolding, name interval variables, and declare conditional heads whose claim form is a disjunction or an unless. On benchmark100 it reaches 59 of 139 provisions with at least one real grounded condition (50 grounded, 9 partly, 55 opaque-only, 25 refused), against 2 of 139 for the strict pipeline alone. Under the climb standard (benchmark100/run_climb.py: the pre-registered faithful model must verify and every mutation must be refuted), 53 of the 80 deterministic provisions are grounded. The SIR arithmetic extension (exact rational terms: products, sums, differences, min and max, compared term against term) and the whole-claim case-split patterns grounded 17 of the 20 provisions whose models the earlier SIR could not express; the other three stay blocked on named reasons (a sibling-case model gap, a truncated harvest, a calendar duration). No mixed or open_or_delegated provision is grounded, partly grounded, or carries a grounded condition. An opaque-only reference is not semantic coverage of a provision's substance. Not yet done: no head-to-head accuracy comparison against direct LLM reading has been run.

## Proof Lab

A visual test page for skeptical readers: [examples/proof-lab/proof-lab.html](examples/proof-lab/proof-lab.html). Fourteen cases generated by the kernel itself: ten faulty and correct formalizations, and four attacks on certificates. Regenerate it and the file must come out byte-identical. CI checks this on every commit.

```bash
python examples/proof-lab/generate_proof_lab.py
git diff --exit-code examples/proof-lab/proof-lab.html
```

## A worked example, end to end

Source (Canada Elections Act s. 3, verbatim):

```
Every person who is a Canadian citizen and who on polling day is 18 years of age or older is qualified as an elector.
```

A Lean file stating the rule:

```lean
def elector (age : Nat) (citizen on_polling_day : Bool) : Prop :=
  age ≥ 18 ∧ citizen ∧ on_polling_day
```

The Lean bridge type-checks the file with the real Lean kernel (Lean 4.23.0), extracts the named definition, and Semantica checks its meaning against the grounded source:

```
lean_compiles: True
verdict: VERIFIED
worlds checked: 604 admissible worlds in the declared domain
```

The certificate carries the source text and its SHA-256, the reference expression `(age ≥ 18 ∧ citizen ∧ on_polling_day)`, the candidate, the grounding rules used, the evidence spans, and the result. `semantica verify certificate.json` re-grounds the source, re-parses the candidate, and re-runs the kernel before accepting any of it.

The trusted computing base is the kernel (`semantica/kernel.py`), the SIR semantics (`semantica/sir.py`), and the grounding rules named in each certificate (`semantica/grounding.py`). Everything else, including whoever or whatever wrote the model, is untrusted.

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

Cross-check the verdict with the SMT backend (needs the optional z3-solver dependency, `pip install ".[smt]"`). The certificate records the method, and verification re-runs the exhaustive kernel and requires the same state. Above 10,000 worlds the SMT backend decides without enumerating first: a REFUTED verdict still rests on a witness replayed through direct evaluation, and a VERIFIED verdict there asks cvc5 for a proof of unsatisfiability and pins the proof's SHA-256 in the certificate. The certificate's reasons state plainly when no proof could be produced and the verdict rests on one solver:

```bash
semantica check source.txt model.lean --backend smt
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

### Tools

- `tools/lean_bridge.py source.txt model.lean <definition>`: type-checks a real .lean file with the Lean kernel found on PATH or in `~/.elan/bin`, extracts one named definition textually, and checks its meaning. Verdicts: VERIFIED or REFUTED as usual; LEAN-REJECTS when the file does not compile; UNSUPPORTED when the body is outside the textual fragment.
- The elaboration path, `check_lean_model_elaborated` in the same tool, goes further: the file is built by the real Lean toolchain (v4.36.0) in a throwaway Lake project, and lean/export, a Lean program in this repo, lowers the elaborated definition: helper definitions unfolded, let bindings substituted, if/then/else case-split, linear and rational arithmetic normalized (1.5 * rate ≥ 200 lowers to rate ≥ 400/3), structure projections named (p.age, p.citizen), and bounded Nat quantifiers expanded over their range. The Lean version is recorded in every result. Non-linear and higher-order constructs are UNSUPPORTED, named.
- `tools/smt_crosscheck.py`: compares the exhaustive kernel against a Z3 encoding on the benchmark corpus plus generated expression pairs, and replays every SMT witness through direct evaluation.
- Optional dependencies: `pip install ".[smt]"` for z3-solver, `pip install ".[dev]"` for z3-solver plus Hypothesis (the fuzz tests). The package itself has no required dependencies.

## Guarantees and limitations

Semantica is designed around the following properties. Each one is scoped to the declared evidence, domain and assumptions in the certificate:

- **Soundness:** Accepted formal claims follow from declared premises. If the kernel says VERIFIED, the candidate and the reference agree on every admissible world in the declared domain.
- **Traceability:** Semantic assertions reference their source spans and grounding rules.
- **Reproducibility:** Identical inputs produce identical verification results and identical certificate IDs.
- **Independence:** Certificates can be checked without the originating AI. The author's identity is excluded from the certificate hash and ignored by verification.
- **Preservation:** Verified translations retain their declared semantics; exceptions, thresholds and deontic force are checked, and deleting one produces a counterexample.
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
- **5 Robust interpretation** — The claim holds across the reference interpretation and every competing interpretation supplied with the check, where at least one competing interpretation carries independent provenance: a source text of its own, different from the main source, that grounds under the declared rules to exactly that competing interpretation. Verification re-grounds every provenance text, so a dummy string, or the main source with a trailing space, mints nothing. The French text of the same provision is the canonical case. A bare formula supplied on its own also mints nothing, however it is written, because one person's rewrite of a reading is not a second interpretation. Any competing interpretation that disagrees on an admissible world makes the result AMBIGUOUS instead, so Level 5 is reachable only through independent sources that agree.

Even Level 5 remains relative to its evidence model and to the interpretations actually supplied.

## Supported fragment

Semantica verifies a deliberately small, decidable fragment. Claims outside it return UNSUPPORTED rather than a guess. Grounding matches whole clauses, never substrings: a source with anything beyond one supported clause shape returns UNSUPPORTED rather than a partial reading, and every remaining word of the source must be accounted for as inert wording or a declared opaque condition.

Grounding rules:

- **G1-at-least** — "<subject> must be at least N years old" and the hours forms, giving `must(age ≥ N)` over ages 0 to 150 (hours: 0 to 168). The source states an obligation, and the modality is part of the claim.
- **G1-more-than** — "more than N" / "over N", giving the strict comparison.
- **G1-at-most** — "at most N", giving the non-strict upper bound.
- **G1-less-than** — "less than N" / "under N", and the overtime form "beyond N hours per week", giving the strict upper bound or the overtime threshold.
- **G2-accompaniment** — "A person under N shall not enter <venue> unless accompanied by a X or Y" as the entire source, checked over age and the named accompaniers. Only an allowlisted venue phrase, or nothing, may stand between "enter" and "unless".
- **G3-age-or-older** — a sentence stating that a person "is N years of age or older", where every other condition in the sentence is one of the declared opaque conditions.
- **G3FR-ans-ou-plus** — the French form, "a N ans ou plus", with the French opaque conditions (citoyen canadien, le jour du scrutin). The French and English references for the same provision are identical expressions.
- **G4-attained-age** — "has attained the age of N years" or "has attained age N", under the same accounting as G3.
- **C1-compositional** — the second pipeline (semantica/compositional.py, opt-in): a provision is decomposed into clauses; each clause is grounded by a declared pattern with its exact span, or carried as an opaque predicate quoting its exact words. Modality is read per provision, a trailing unless-clause becomes a defeasible node, and French numeric shapes ground beside the English ones, so the two official texts of a provision can be grounded independently and compared.

Declared opaque conditions, each named in the certificate with its source span: `a Canadian citizen` (citizen), `on polling day` (on_polling_day), `before the end of the taxation year` (before_taxation_year_end), `a resident of Canada` (resident_of_canada), and their French counterparts. An opaque condition enters the reference as an uninterpreted boolean; its own meaning is not checked, and dropping it from a model is REFUTED.

Candidate formalizations may be Lean-style definitions, plain expressions (`age ≥ 18 ∨ parent ∨ guardian`), or SIR JSON. Models may use must(...), may(...) and must_not(...) for deontic force, and (R unless E) for an exception that suspends a rule. Full details in [docs/SCOPE.md](docs/SCOPE.md).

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

Two kinds of contribution exist, and they go to different places.

A core contribution improves Semantica itself: the kernel, the SDK, the protocols, the exporter, the packaging, or the documentation. Core work lands in this repository as a pull request with tests. A protocol change needs a new protocol version and a new freeze record. The frozen versions never change in place.

An independent extension adds a domain: a legal system, a language, a scientific field, a set of custom types, or an interpretation method. Extension work lives in your own repository, built on the public protocol in [docs/EXTENSION_AUTHORING.md](docs/EXTENSION_AUTHORING.md). It needs no pull request here and no maintainer approval. If an extension attempt exposes a gap in the public surfaces, file an issue with a minimal example. The gap report is the core contribution.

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
