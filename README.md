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

**Meaning should be verifiable.** A lawyer, an AI or a court can propose a reading. Another reader can inspect the premises, test a rival interpretation and produce a concrete case where the two disagree.

**[1,000 formal comparisons](#can-semantica-check-unseen-formal-rules) · [LawLib](#optional-lawlib-reasoning) · [Benchmark results](#benchmark-results) · [Quickstart](#quickstart) · [Worked example](#a-worked-example-end-to-end) · [Verification limits](#the-theoretical-limit)**

## Try Semantica

**[Try an English sentence](https://richardsondx.github.io/semantica/#case/ontario)** — “If you live in Ontario you can eat chocolate.” Select **No**. The sentence gives no decision outside Ontario. Compare that with an explicit restriction, edit the rule, or download a Lean proof. The reader supports [specific sentence forms and an optional local OpenAI helper](web/README.md#english-sentences).

**[Test a regulatory rule in your browser](https://richardsondx.github.io/semantica/#lean)**. No installation or account is needed to experiment.

Can an exemption always excuse an organization from filing a report? The example starts with three rules.

```text
Must file a report.
If exempt, need not file a report.
If emergency, must file a report.
```

1. In **Test a claim**, leave “If exempt is true” and “Excused” selected. Choose **Inspect these facts**. The organization is exempt, but there is an emergency. The last rule has higher priority, so the report is required.
2. Change the claim to “If emergency is true” and “Required”. The browser checks both values of the exemption flag. Edit the rules to test your own assumptions.
3. Choose **Download .lean** and [check the exported theorem locally](web/README.md#evidence-and-privacy). Use **Share → Copy link** to send an editable snapshot. Anyone with the link can read its inputs. **Drafts** saves work in this browser for seven days.

| Try a tool | What you can do |
| --- | --- |
| [Semantica Diff](https://richardsondx.github.io/semantica/) | Swap two rules and find the cases where a decision changes. |
| [Ambiguity Explorer](https://richardsondx.github.io/semantica/#ambiguity) | Start from a single clause and find a case separating two readings. |
| [Rule Debugger](https://richardsondx.github.io/semantica/#debug) | Change facts and trace which exceptions win. |
| [Policy Test Generator](https://richardsondx.github.io/semantica/#tests) | Compare a revision against a baseline and export regression cases as JSON or CSV. |
| [Text to Lean](https://richardsondx.github.io/semantica/#lean) | Write [controlled English rules](web/README.md#write-a-policy), challenge a claim and download Lean source. |
| [Interactive Logic Lab](https://richardsondx.github.io/semantica/#lab) | Edit a finite model and export a proof for the selected scenario. |

### Can a comma change the answer?

Open the [Ambiguity Explorer](https://richardsondx.github.io/semantica/#ambiguity). Enter one clause and inspect two candidate readings. Change the facts, share a case, or download a Lean proof of exactly when the readings disagree.

- **[Oxford comma](https://richardsondx.github.io/semantica/#oxford)** · Does a driver who distributes goods without packing them fall within the exemption? Compare the two groupings of a list ending from [O’Connor v. Oakhurst Dairy](https://media.ca1.uscourts.gov/pdf.opinions/16-1901P-01A.pdf).
- **[Rogers and Bell Aliant](https://richardsondx.github.io/semantica/#rogers)** · Can a party exit a five-year term with one year of written notice? Compare months 12 and 60. The [Slaw article](https://www.slaw.ca/2007/08/22/rogers-wins-comma-contract-dispute-with-bell-aliant/) and [CRTC review](https://crtc.gc.ca/eng/archive/2007/dt2007-75.htm) explain why the French version mattered.

[Seven supported constructions](web/README.md#ambiguity-explorer) include examples where different readings always agree. This experimental parser proposes hypotheses. The proof concerns the models, not which legal interpretation is correct.

### Pick a Logic Lab experiment

- **Rules and time** · [Must an agent act, or may it act?](https://richardsondx.github.io/semantica/#lab) · [Which exception wins?](https://richardsondx.github.io/semantica/#exceptions) · [Does a remedy erase a breach?](https://richardsondx.github.io/semantica/#deadlines)
- **Cause and alternatives** · [Would flipping one input change the outcome?](https://richardsondx.github.io/semantica/#causal) · [What if the closest alternatives disagree?](https://richardsondx.github.io/semantica/#counterfactual)
- **Worlds and information** · [Is the claim possible or necessary?](https://richardsondx.github.io/semantica/#modal) · [Can an agent believe something false?](https://richardsondx.github.io/semantica/#epistemic)
- **Space and probability** · [Does the building fit inside the lot?](https://richardsondx.github.io/semantica/#spatial) · [Does the event meet the threshold?](https://richardsondx.github.io/semantica/#probabilistic)

The browser evaluates the model in JavaScript. Lean checks the exported statement when you run it. A proof applies to the encoded assumptions. Whether they capture the intended regulation still needs review.

![Lean Canadian Law organizes legislation. Semantica compares formal interpretations and finds cases where they disagree.](docs/social/00-comparison.png)

## What is Semantica?

Semantica compares formal readings. The built-in text grammar covers selected numeric thresholds and Boolean conditions. Its grounding rules are trusted premises. A successful comparison does not establish that a reading is the intended meaning of a source.

A binding identifies a target in a trusted Lean project. The proof routes certify only the exact Lean statement in the envelope. Replay needs the original project, source snapshots, dependencies and toolchain. See [bindings](docs/BINDINGS.md) and the [0.2 migration guide](docs/INTEGRITY.md).

Three verification routes cover three kinds of declaration:

- Route A extracts a supported declaration to SIR automatically and compares it with the declared interpretation.
- Route B checks a proof-carrying adapter that maps a project type to a supported representation. The certificate covers the preserved property the adapter proves, at its declared scope.
- Route C checks a native Lean theorem that states the reference meaning and proves its relation to the declaration.

Checks return VERIFIED, REFUTED with a concrete counterexample, AMBIGUOUS with a distinguishing world, or an explicit refusal. The 13 result dimensions stay separate in every report. A formal correspondence result leaves dimensions such as independent review and dependency closure marked as unchecked until something establishes them.


[All five shareable figures and supporting evidence](docs/social/README.md)

## What happened on real legislation?

We deliberately changed “five consecutive years” to “six” in a test copy of the Canada Labour Code vacation rule. At 60 months the altered rule gave two weeks of vacation instead of three.

![The first vacation mismatch appears at five years with the same employer.](docs/social/01-vacation.png)

**418 scenarios across four provisions matched answers derived from federal guidance.** We held other conditions fixed. A fifth provision required manual modeling.

![Ten voting scenarios, 133 each for vacation time and pay, 142 for notice, and 266 manual severance cases.](docs/social/04-canada.png)

Both existing readers answered the election question correctly. Neither produced a complete answer to the four labour questions. A separate experimental reader built on these examples matched the three vacation and notice schedules. Severance still requires a supplied interpretation.

The smallest case shows the gap. A rule says a person must be at least 18 years old. A formalization writes the condition as `age > 18`. Lean accepts the definition and proves properties about it. The definition still excludes every 18-year-old, and the rule includes them.

Semantica compares the declaration with the declared interpretation `age >= 18`:

```
SEMANTICA: REFUTED
Counterexample: age: 18
The formalization excludes a case the interpretation includes.
```

The corrected formalization, `age >= 18`, verifies against the same interpretation on every world in the declared domain. The check runs on the declaration a project already has. The project keeps its definitions and gains a recorded link between each definition and its declared meaning.

A mathematical proof can be correct even when the statement it proves misrepresents its source. And a reported error in a source can be wrong even when every proof in the project is valid. Both failures live in the same place: the meaning of the statement, which no proof kernel checks.

[See the five provisions, outcomes and limits](lawcheck/README.md) · [Compare the readers](lawcheck/results.svg)

## Can Semantica check unseen formal rules?

![SSVB-1000 synthetic benchmark. 450 correct agreements, 450 errors caught and 100 justified abstentions.](docs/social/02-results.png)

**Semantica gave 900 correct decisive answers on 1,000 synthetic problems.** It flagged conflicting premises on the other 100. Those earned zero credit, so 90% was the highest possible score on this mix. We observed no false verifications.

The [frozen version](https://github.com/richardsondx/semantica/commit/255f5873d075addf1925f6e57ca49a13fcdd4eeb) was tested on 50 reasoning patterns. A separate agent generated the cases after the code freeze. Another independently checked the decisions and witnesses against the original formal specifications. The study measures comparison over declared inputs. Reading an unfamiliar statute and deciding which premises govern are separate tasks.

![In one synthetic problem the two rules agreed in 1,276 scenarios and disagreed in four.](docs/social/03-difference.png)

[Results by family and limitations](ssvb/report/README.md) · [One error in just four of 1,280 combinations](ssvb/report/example.svg) · [Study protocol](ssvb/PROTOCOL.md)

### What about different reasoning patterns?

In a separate open test, Semantica accepted all 16 equivalent rewrites and caught all 16 deliberate errors. These rules compare quantities that change together, such as the filing date, service date and grace period. [See how they differ from the original 50 patterns and replay the checks](patterncheck/README.md).

### What holds for rules we have never tested?

Lean proves that the [boundary checker](docs/BOUNDARY.md) decides equivalence for **every finite rule built from fixed integer thresholds and Boolean facts** in its supported grammar. It covers all integer inputs, including values beyond the test examples. A rule can combine assumptions, exceptions and priority branches in any order. The proof applies to the Lean checker. It does not certify the Python implementation, automatic interpretation of text or rules comparing two changing quantities.

<!-- assurance:start -->
## What can Semantica check today?

Suppose a rule says **“18 years of age or older”** and an AI writes **“over 18.”** Both mention the same number. Who loses eligibility?

![At 18 the first rule says yes and the second says no. At 16, 17, 19 and 20 the answers agree.](assurance/results/election.svg)

The [Canada Elections Act example](benchmark100/provisions100.json) holds citizenship and polling day fixed. Semantica finds a person the rewrite excludes. Run `semantica demo` for a simpler age rule and its corrected version.

| Question | What the checker can show |
|---|---|
| Can two conditions both hold? | For two independent counters, **5 days and 24 hours** satisfy both `days ≥ 5` and `hours ≥ 24`. That single example refutes “no case satisfies both.” If both measure one interval, specify the conversion first. [Timing example](examples/hardest-case/) |
| Did a rewrite drop an exception? | Test someone below the minimum age with an accompanying adult. A blanket age limit and a rule allowing accompaniment give different answers. |
| Could an assumption hide an error? | Exclude 18-year-olds and the age rules agree on the remaining ages. Restore them and the disagreement returns. |
| Is the text enough to decide? | Missing context can leave the answer **insufficient**. Wording outside the grammar is **unsupported**. Neither counts as agreement. |

### Who interprets the text?

![A reviewer supplies context. Semantica checks a proposal against a reference reading. Lean can check supported translations.](assurance/results/workflow.svg)

| Task | Lawyer | AI alone | AI + Semantica |
|---|---|---|---|
| Read the text, context and precedents | Argues for a reading | Drafts a reading | AI drafts it. A reviewer chooses the premises. |
| Compare rival readings | Reasons through examples | Can suggest examples | Checks the encoded alternatives over declared cases |
| Challenge a conclusion | Questions facts and authority | Can suggest objections | Can return a concrete case with different answers |
| Let someone else check | Shares the argument and sources | Shares the response | Can also supply a replayable certificate for the formal claim |

These are roles, not measured rankings. An AI is optional. A reviewer still has to check whether the premises capture the relevant law.

### What changes the answer in a dispute?

![In the Rizzo model bankruptcy separates a direct-action reading from one allowing indirect termination.](assurance/results/dispute.svg)

In this [recorded experiment](assurance/results/summary.json), neither reading wins before the supplied authority rule applies. With both authorities present, the contextual reading wins. Remove the higher authority and the narrow reading wins. This tells a reader **which premise to challenge**. It cannot establish which precedent ought to govern.

## Benchmark results

### Did it accept correct rules and catch errors?

![400 correct versions accepted and 600 faulty versions caught on five controlled patterns.](assurance/results/outcomes.svg)

**Refuted is a success here.** We deliberately introduced mistakes. For every one, Semantica had to produce a case where the faulty rule changed the answer. Declining the test would fail it. The [test generator](assurance/oracle.py) varies age, hours, ranges, citizenship and accompaniment across 40 thresholds each.

<details>
<summary>Would checking the numbers alone work?</summary>

![A number-only check accepted 520 faulty versions.](assurance/results/baseline.svg)

A number check misses the difference between “over 18” and “at least 18.” [Inspect every candidate](assurance/results/candidates.jsonl).

</details>

### How much statutory text can it handle?

![Of 139 excerpts, 53 of 80 rule-based examples pass a local check. The remaining categories involve judgment or delegation.](assurance/results/coverage.svg)

A **local pass** means the extracted expression agreed with the project’s proposed model and caught its supplied edits. The project uses phrase maps developed on these excerpts. An omitted exception could be missing from both sides.

| Different questions about the same 139 public excerpts | Result |
|---|---|
| Did the flexible reader find even one comparison, such as a minimum age? | 60 / 139, including 10 with an explicitly unparsed clause |
| Did the strict grammar recognize the entire excerpt? | 2 / 139 |
| What happened to the deliberately edited models supplied with these excerpts? | Strict checker caught 6 and declined 226 |

**What would 139/139 mean?** Every excerpt should have an auditable account of what was checked and what remains open. A comparison cannot express every rule. Already, 6 local passes needed no numerical comparison. Start with the 27 unresolved rule-based excerpts, trace the outside provisions flagged in 20 passes, then isolate testable clauses in the rest. Evaluate new rules on fresh legislation before claiming broader coverage.

[See the next check for each excerpt](assurance/results/roadmap.md) · [Inspect the raw results](assurance/results/provisions.json)

### Does it work on new documents?

![Transfer-100 results on one day-count passage per Act](assurance/results/transfer.svg)

We froze the checker and sampling rules before collecting excerpts from 100 other Canadian Acts. The strict reader declined 100. The flexible reader found a comparison in 51, returned no comparison in 5 and declined 44. It flagged opaque clauses in 49 outputs. A correct number can still be attached to the wrong event.

Separately, we **supplied** an inclusive day limit using the first number from each passage. The checker accepted 100 equivalent rewrites and caught 100 one-day errors at the exact boundary. These are repeated arithmetic tests of one pattern. The original legal deadlines may have different meanings.

[First-run data and sampling limits](transfer100/README.md) · [Source passages](transfer100/sample.json)

**Follow-up on the same public sample.** The [timing inspector](docs/DEADLINES.md) located a time condition and its triggering words in 62 excerpts, including 17 with a sitting-day clock. The checker flags 35 excerpts for additional time evidence. These groups overlap. This is a development diagnostic with different criteria from the frozen run.

### Canadian Legal Benchmark (SCLB-100)

![100 topics have tests. 15 staged fixtures and 85 four-stage simulations.](assurance/results/sclb.svg)

**100 of 100 case topics have staged tests under two protocols.** They answer two different questions.

- **Can two proposed rules change the answer?** For 85 topics we wrote hypothetical rules and tested all 552 combinations of their stated facts. For example, if someone receives a warning and signs a form without confirming understanding, does the signature suffice? The two rules in case 006 disagree. Each simulation also adds an exception, removes a fictional higher precedent and checks for tampering with both records. [Explore each question and the facts that change the answer](benchmark_sclb/RESULTS.md#case-explorer).
- **Does Semantica handle a selected issue as expected?** The 15 staged examples passed their applicable checks. In 7 the expected behavior was to decline a decision. Only these staged examples contribute to the table.

| What the test asks Semantica to do | Passed / applicable |
|---|---:|
| Test the initial reading or decline the question | 15 / 15 |
| Apply supplied context or interpretive rules | 14 / 14 |
| Change the available precedents | 11 / 11 |
| Challenge the result with altered inputs or certificates | 15 / 15 |

Under the original protocol coverage is 2/2 controls, 13/18 development cases, 0/20 validation cases and 0/60 holdouts. Public hypotheticals expose the topics. They cannot support an unseen-case claim. No blind outcomes were scored.

[Case-by-case results](benchmark_sclb/RESULTS.md) · [Benchmark design](benchmark_sclb/README.md)

### Can we reproduce the software checks?

![1,048,576 arithmetic comparisons agreed, 320 altered certificates rejected and 4 injected bugs detected.](assurance/results/checks.svg)

Run `python -m assurance.run` to regenerate the measurements and compare them byte for byte with this checkout. The tests measure behavior on published examples. They cannot estimate accuracy on unseen laws or demonstrate that AI advice improves.

[Reproduce the results](assurance/README.md) · [Download shareable figures](assurance/social/) · [Raw measurements](assurance/results/summary.json)

<!-- assurance:end -->

## Quickstart

Start in the Semantica checkout with an activated Python environment and Elan installed. Use a trusted Lean 4.36.0 project that builds the module containing your definition.

Step 1: build and install the wheel.

```bash
export SEMANTICA_CHECKOUT="$PWD"
python -m pip install build
python -m build --outdir /tmp/semantica-dist
pip install /tmp/semantica-dist/semantica-0.2.0-py3-none-any.whl
```

Step 2: initialize your Lean project as a Semantica project.

```bash
cd /path/to/my-lean-project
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
if resolved.status != "ok":
    raise SystemExit(f"{resolved.status}: {resolved.reason}")
candidate = Expr.from_json(resolved.sir)
result = project.verify_expressions(
    parse_expression(binding.reference_representation),
    candidate, int_domain("age", 0, 150))
print(result.state)
```

For `def eligible (age : Nat) : Prop := age ≥ 18` in the indicated namespace this prints VERIFIED. The strict comparison gives REFUTED at 18. This checks the exported SIR over 0 through 150. The wheel locates the external exporter via `SEMANTICA_CHECKOUT`. See [packaging](PACKAGING.md).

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
4. Use the workspace bridge for route A. For routes B and C run `semantica discover`, then `semantica check --changed`. This compares input hashes and rechecks every proof, including unchanged ones.
5. Use `semantica report` to inspect historical `recorded_state` and `recorded_dimensions`. Replay a positive Lean envelope with `semantica verify semantic/envelopes/ID.json --project .` inside a trusted workspace. This runs Lake.

Toolchain support today: Lean v4.36.0 for the root package, the exporter, and consumer projects. Lean v4.23.0 works for consumer projects over the Nat, Int, and Bool fragment. The v4.23.0 toolchain has no core `Rat` for consumer literals, and the matrix names that limit. Any other toolchain receives an explicit unsupported reply from the bridge. Full detail: [docs/TOOLCHAIN_COMPATIBILITY.md](docs/TOOLCHAIN_COMPATIBILITY.md).

## Extend Semantica

A domain extension is a separate package that implements the public extension protocol. It lives in your repository and registers its providers explicitly in your project. Semantica core stays unchanged.

The protocol offers eight interfaces: source providers, grounding providers, type adapters, interpretation policies, authority providers, dependency resolvers, verification backends, and reporters. [docs/EXTENSION_AUTHORING.md](docs/EXTENSION_AUTHORING.md) gives each interface, its method signatures, the data types it returns, and a minimal working example.

Providers supply data and evidence. Use `SemanticProject.verify_with_providers` for a pinned source and a proposed SIR reading. Policies, custom encodings and backend evidence require consumer orchestration. New formal semantics need a Lean proof or a supported verifier. Registration alone cannot certify them.

## Architecture

- The finite kernel operates on SIR. The built-in interpreter contains English, French and Canadian patterns. Use explicit expressions or providers for other grammars.
- SDK: `semantica.api` (`semantica-sdk/1`). It wraps the trusted kernel and certificate paths and returns results with the 13 verification dimensions kept separate.
- The binding schema is `semantica-binding/1`. Project proofs use `semantica-certificate-envelope/2`. Reissue older project records after reviewing the binding.
- Workspace bridge: `semantica.workspace` resolves a declaration inside the consumer Lake workspace and runs the exporter against the consumer build. It builds one exporter variant per toolchain, because compiled Lean artifacts belong to one toolchain each.
- Adapters: route B adapters and route C native proofs let a project connect its own types and statements to the verification paths. The adapter code and proofs live in the consumer project.
- The registry resolves pinned snapshots. Only a matching binding rechecked with an explicit trusted provider workspace can reach independently_verified. A bundle ID alone supplies no evidence of closure.
- The default finite checker enumerates worlds. Large SMT checks can instead depend on solver results. See the backend limits below.
- LawLib is optional. Its [reasoning profiles](docs/LAWLIB_REASONING.md) cover nine families with Lean proofs, model checks and certificate replay. Existing legal primitives remain available through the original import.

## Optional LawLib reasoning

LawLib provides **11 checker profiles across nine reasoning families**. You supply a model and choose the semantics. For example, a duty can hold even when someone fails to perform it. A separate temporal check determines whether the deadline has passed.

| Family | Question the model can answer |
|---|---|
| Deontic | Is an action obligatory on a serial frame, or required in every best world satisfying a condition? |
| Defeasible | Does a default survive opposing rules and the declared priorities? |
| Temporal | Has a discrete deadline passed without timely performance? |
| Causal | Would changing a Boolean cause change the effect in this context? |
| Modal | Is an event necessary or possible under K, T, S4, S5 or KD45? |
| Epistemic | What does an agent know under S5 or believe under KD45? |
| Counterfactual | Does a consequence hold in all closest alternatives, or after a specified intervention? |
| Spatial | Does one closed, axis-aligned rational rectangle contain another? |
| Probabilistic | Does an event meet an exact threshold in a finite weighted distribution? |

Import one module, such as `LawLib.Deontic.KD`, or use `import LawLib.Reasoning` for the whole set. The original `import LawLib` remains available. From a checkout with the Python dependencies and Lean toolchain installed, run the [conformance suite](conformance/lawlib/check.py) to compare the checkers with independent calculations and replay the proofs.

```sh
(cd lean/LawLib && lake build LawLib.Reasoning)
python conformance/lawlib/check.py
```

Each proof connects a checker's positive result to its stated proposition. The application supplies the facts, selects the profile and justifies its interpretation. See the [Lean example, model assumptions and limits](docs/LAWLIB_REASONING.md) and [profile manifest](conformance/lawlib/profiles.json).

## Built with Semantica

[Lean Canadian Law](https://github.com/richardsondx/lean-canadian-law/tree/main/semantic) pins English and French source text, checks declared readings against Lean evaluators and replays v2 certificates in CI. Its [coverage report](https://github.com/richardsondx/lean-canadian-law/blob/main/semantic/coverage.md) counts distinct rules separately from proof bindings. The [v2 migration](https://github.com/richardsondx/lean-canadian-law/pull/1257) established 34 bindings for 32 rules.

The [Canada Labour Code pilot](https://github.com/richardsondx/lean-canadian-law/pull/1259) adds four proofs for section 230, bringing the total to **38 bindings covering 36 distinct rules**. It uses a defeasible rule for layoffs, a service schedule, a deontic check for the notice or wages duty and a temporal check for the written statement. In the [worked example](https://github.com/richardsondx/lean-canadian-law/blob/a8a44ff47aa2f1689a93ee88bea0b7f45ba8e6ad/semantic/labour.md), the employer meets the combined notice and pay minimum but misses the statement deadline by one day. Regulatory findings and whether delivery was as soon as possible remain outside the proofs.

[Historical conformance results](CONFORMANCE.md) describe version 0.1.0. They predate the proof replay and source requirements in 0.2.0. The Canadian benefit calculation requires a separate proof of its arithmetic. Its statutory exceptions and eligibility conditions remain distinct obligations.

## Prompts for AI agents

Each prompt below is self-contained. Paste one into a coding agent that has access to your project and to a Semantica checkout or wheel.

### Integrate Semantica into my existing Lean project.

> Integrate Semantica into this Lean project. Use only the public surfaces: the `semantica.api` SDK, the binding protocol in docs/BINDINGS.md, the workspace bridge, and the `semantica` CLI. Run `semantica init` and `semantica doctor` first. Pick one existing declaration, pin its source text under `semantic/sources/`, and write one binding for it with an exact expected scope. Check the binding and report the state, the 13 dimensions, and any counterexample. Keep my existing definitions unchanged. A domain need never justifies a change to Semantica core. If the public surfaces cannot express a check, report the gap with a minimal example and stop that check.

### Build a custom semantic extension for my domain.

> Build a semantic extension for my domain as a separate package in my repository. Follow docs/EXTENSION_AUTHORING.md. Implement only the provider interfaces my domain needs, register them explicitly with descriptors that declare protocol `semantica-extension/1` and the exact capabilities used, and pin every source revision with a content hash. Providers propose interpretations, evidence, and proof artifacts. The trusted kernel decides verdicts, so return no verdict from any provider. Keep all domain logic in my package. A change to Semantica core means the design is wrong. Report the gap instead, with a minimal example.

### Challenge an existing semantic interpretation.

> Challenge the semantic interpretation in this binding. Read the binding, its pinned source text, and its certificate envelope. State an alternative interpretation as a declared reference, with its own evidence spans and assumptions. Run the comparison through the public SDK and report the result: VERIFIED, REFUTED with the counterexample, AMBIGUOUS with the distinguishing world, or a refusal with its named reason. Replay the envelope and report whether it still matches its inputs. Change no source text and no formalization during the challenge. A disagreement stands as a finding until adjudication against the source settles it.

## What VERIFIED means

The standard text certificate covers the declared finite domain. Workspace route A compares an exported expression on the supplied domain. Routes B and C establish the displayed theorem only. The standalone Lean bridge has its own proof replay. Source interpretation and authority remain open to review.

| Participant | Responsibility |
|---|---|
| Human or optional LLM | Propose readings, formalizations, context and challenges. Model calls stay outside verification. |
| Grounding rules | Turn supported source phrases into a reference expression with evidence spans. State what remains opaque. These are trusted premises. |
| Deterministic checker | Compare formal expressions, report a witness, or decline a claim it cannot establish. |
| Independent reviewer | Check source version, omitted provisions, competing readings, facts and authority. Replay the result against the original inputs. |

A valid certificate can record **REFUTED** or **INSUFFICIENT**. Check its verdict. Replay establishes the integrity of that result. It cannot decide whether every relevant reading was proposed.

See [the verification contract and research plan](docs/VERIFICATION.md) and [the adversarial review prompt](docs/ADVERSARIAL_REVIEW.md).

## Scope, stated up front

Supported today:

- G5-age-interval checks whole clauses such as “The applicant is at least 18 but under 65 years of age.” Two explicit bounds must refer to the same subject. This additional supported form is separate from open prose.
- English age and hours thresholds stated as whole clauses (rules G1-at-least, G1-more-than, G1-at-most, G1-less-than), the accompaniment exception rule (G2-accompaniment), "is N years of age or older" (G3-age-or-older), "has attained the age of N years" (G4-attained-age), and the French "a N ans ou plus" (G3FR-ans-ou-plus), with a small declared set of opaque side conditions (citizen, on_polling_day, before_taxation_year_end, resident_of_canada)
- Candidate models as Lean-style definitions, plain expressions, or SIR JSON, with flipped comparators (18 ≤ age), deontic wrappers (must, may, must_not), exception expressions (R unless E), and prioritized decision lists whose first matching guard decides the outcome, so an exception can invert a default rather than only suspend it
- Five legal layers, each stated as declared data and covered by tests: bilingual shared meaning for the English and French versions (semantica/canons.py, with the Lean model in lean/LawLib/LawLib/Bilingual.lean); a canon pipeline with a declared priority order, where strict penal construction acts only as a fallback on penal provisions; non-retroactivity checks over declared dates (rules/canons/non-retroactivity.yaml); Tier 5 constitutional invalidation (lean/LawLib/LawLib/Invalidation.lean); and DocumentContext, which gives contracts the same hash checks as statutes (semantica/context.py)
- Cross-provision priority links and scoped definitions, stated as declared data: "subject to", "notwithstanding", and "despite" headers with declared links lower to a decision list and are recomputed at certificate verification (semantica/priority.py, Lean mirror in lean/LawLib/LawLib/Priority.lean); definition bindings carry an Act, Part, or section scope and apply only inside it (semantica/definitions.py, Lean mirror in lean/LawLib/LawLib/Definitions.lean)
- Offline certificate verification: a certificate re-grounds its source, re-parses its models, and re-runs the kernel before it is believed. A certificate may also carry an attested validity window and an official source URI, covered by its hash and format-checked at verification; those two fields are attested metadata, labelled as such, because the kernel derives meaning from text and cannot derive when a provision was in force

Not supported, and refused as UNSUPPORTED rather than approximated:

- General prose. Most real statutory text is refused; the measured coverage is in the benchmark results above
- The expression CLI accepts Lean-style syntax as SIR shorthand. It does not compile Lean. Use the bridge below for a claim about a real declaration. It requires a trusted standalone module, supported Nat, Int or Bool parameters, and a successful translation proof. Division, unsupported types and unproved translations are refused.
- Automatic discovery of permissions, negation, applicable canons, legal priority, precedent and amendment histories. Declared context can be tested separately.
- The elaboration bridge (tools/lean_bridge.py) lowers constructs from the term Lean itself elaborated: helper definitions unfolded, let bindings substituted, conditionals case-split, linear arithmetic normalized, structure projections named, bounded Nat quantifiers expanded. Higher-order and non-linear constructs remain outside, and are reported by name
- Grounding of permission or negated sources, and amendment versioning beyond the declared non-retroactivity checks. Statutory priority, canons of construction, and precedent are not grounded from prose. They enter only as declared data: a context, a canon file, or an authority graph with named tiers and dates. Open-textured standards and discretion stay refused

Full detail: [docs/SCOPE.md](docs/SCOPE.md).

## Does it improve AI accuracy?

The six-case AI pilot originally scored 5/6 for AI alone and 3/6 for each tool arm. The scorer rejected two correctly intended abstentions in each tool arm. The [corrected offline rescore](benchmark_sclb/arm_outputs/pilot_v2_rescore.json) gives all three 5/6 on the same replies. In the Semantica arm two replies abstained, one wrong reading was refuted and three correct readings passed the kernel. Only two had a verified certificate. This sample cannot establish an accuracy advantage. Run `python benchmark_sclb/pilot_metrics.py` for the breakdown.

```bash
python benchmark_sclb/run_sclb.py
```

## Evaluation and reproducibility

[Download the benchmark summary card](assurance/social/summary.png) · [All figures and captions](assurance/social/)

- **2030 automated tests** in the suite; **2030 of them run in CI** on Python 3.10 to 3.12 on every commit. CI installs Lean via elan, so the Lean bridge tests and the Lean kernel model tests run there too.
- Property fuzzing (Hypothesis) and the SMT backend tests run in CI. CI also runs the Z3 cross-check tool against the kernel: 96 model pairs, 0 disagreements.
- The kernel's decision procedure is modelled in Lean 4 (lean/SemanticaKernel.lean) over an exact rational model of the SIR core, modality and decision lists included, with soundness, counterexample validity, and non-vacuity proved inside Lean's own kernel, no `sorry`. The Python code itself is not verified; the model is the design, proved.
- Curated benchmark (benchmark/): 32 of 32 entries pass. 13 entries ground, 19 are adversarial refusals, and 20 faulty mutations are all refuted. Expectations were committed before the first run; the baseline run and the final run are both in git history.
- Previously preregistered statutory development corpus (benchmark100/): 139 real Canadian federal provisions, each with a GROUND or REFUSE prediction written from reading the text and committed before the run. Result: 2 of 139 grounded (coverage, after the stage 1 rule growth), 137 refused, 138 of 139 predictions match the observed routing (always refusing also matches 138 predictions), 0 false accepts, 6 of 6 mutations on the grounded provisions refuted. The grounded provisions are the Canada Elections Act s. 3 (English; its French text grounds to the identical reference) and Canada Pension Plan s. 44(1)(d)(i)(A), grounded since stage 1 added the "has reached N years of age" form.
- Canadian law pilot (use-cases/lean-canadian-law/): 2 of 5 real provisions grounded (the Elections Act in English and French); 3 of 5 refused.
- Canadian Legal Benchmark (benchmark_sclb/): 100 Supreme Court of Canada cases in a pre-registered manifest, with 60 holdout entries locked by hash. Fifteen cases are populated today. Stage 1 passes 15 of 15 populated cases, stage 2 passes 14 of 14, stage 3 passes 11 of 11, and stage 4 passes 15 of 15. Seven of seven refusal cases refuse at stage 1. False verifications accepted: 0. Invalid certificates accepted: 0.
- A README sync test (tests/test_readme_sync.py) runs in CI and fails the build if the numbers on this page drift from the register, the grounding rules, or the collected test counts.
- Contributor architecture: `lean/LawLib/` is a Lean 4 package of shared legal primitives (time, money, deontic force, defeasible priority, Canadian status predicates) that builds with no `sorry` on Lean v4.36.0; a transitive axiom gate allows only `propext`, `Classical.choice`, and `Quot.sound`: the elaboration bridge rejects any definition whose transitive axioms go beyond those three, and `tools/check_statutes.py` applies the same gate to every statute file. Grounding constructs are also declared as data in `rules/<lang>/*.json` packs (premises, positives, negative traps, and mutations, run by `semantica/rulepacks.py`), formalized sections live in `statutes/` with source-pinned meta files checked by `tools/check_statutes.py`, and deceptive clauses live in `traps/` as zero-code JSON fixtures. CI builds LawLib, checks every statute file, and runs every pack and trap on every pull request.

The [local mutation benchmark](benchmark100/CLIMB.md) tests a different claim. It compares local expressions with repository models using declared phrase maps. The report flags external scope dependencies separately. See the [compositional classifications](benchmark100/COMPOSITIONAL.md) for rule C1 (C1-compositional).

## Independent audits

Two external audits of this repository were run in December 2026, plus two judge passes by Gemini 4 Neon (first result FAIL, second PASS WITH FINDINGS). Every reproduced defect was fixed with regression tests. The audit responses, including what remains open, are [docs/criticisms/AUDIT-RESPONSE.md](docs/criticisms/AUDIT-RESPONSE.md) and the judge reports in docs/. The published criticisms of formalizing law in Lean are collected in [docs/criticisms/REGISTER.md](docs/criticisms/REGISTER.md), each with Semantica's verdict on itself: 21 answered, 16 partial, 0 open gaps.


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

The [worked example](examples/lean-condition/) includes the original and faulty declarations, source and both replayable results. Save the source in `source.txt` and the definition in `Model.lean`. From a checkout with elan and Lean 4.36.0 installed, run these commands on **trusted local modules only**. Compiling Lean can execute code.

```bash
python tools/lean_bridge.py source.txt Model.lean elector > result.json
python tools/lean_bridge.py source.txt Model.lean elector --replay result.json
```

The bridge checks the original declaration against the exported expression and, for a positive verdict, the grounded condition. The standard finite check also runs. The Lean bridge type-checks the file with the real Lean kernel (Lean v4.36.0), extracts the named definition, and Semantica checks its meaning against the grounded source:

```
lean_compiles: True
verdict: VERIFIED
worlds checked: 604 admissible worlds in the declared domain
```

The certificate carries the source text and its SHA-256, the reference expression `(age ≥ 18 ∧ citizen ∧ on_polling_day)`, the candidate, the grounding rules used, the evidence spans, and the result. `semantica verify certificate.json` re-grounds the source, re-parses the candidate, and re-runs the kernel before accepting any of it.

The SIR result depends on the parser, grounding, domain, evaluator, certificate code and any selected solver. The Lean path additionally trusts the pinned toolchain, trusted input module and SIR-to-Lean proof statement generator. Its replay rebuilds proofs without the exporter. The embedded SIR certificate alone cannot establish a Lean claim.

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

- `tools/lean_bridge.py source.txt Model.lean symbol` checks a standalone Lean declaration. Both bridge entry points now require elaboration and proof.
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

Full case files, each with its real status, are in [use-cases/](use-cases/). The [original Canadian pilot](use-cases/lean-canadian-law/README.md) measured automatic grounding of verbatim provisions. The [current integration](#built-with-semantica) checks project-supplied readings.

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

It checks explicitly defined claims under the premises of the chosen route.

Interpretation remains open to challenge. Certificates remain independently verifiable.

The verification path also depends on parsing, domain construction, certificate replay and any selected solvers. The Lean bridge adds the toolchain, the trusted local module and the code that generates proof statements. See [the trust boundary](docs/VERIFICATION.md) for the remaining assumptions.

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

A core contribution improves Semantica itself: the kernel, the SDK, the protocols, the exporter, the packaging, or the documentation. Core work lands in this repository as a pull request with tests. A protocol change needs a new protocol version and a migration record before a new freeze. The frozen versions never change in place.

An independent extension adds a domain: a legal system, a language, a scientific field, a set of custom types, or an interpretation method. Extension work lives in your own repository, built on the public protocol in [docs/EXTENSION_AUTHORING.md](docs/EXTENSION_AUTHORING.md). It needs no pull request here and no maintainer approval. If an extension attempt exposes a gap in the public surfaces, file an issue with a minimal example. The gap report is the core contribution.

Find a sentence that Semantica interprets incorrectly.

### Report a semantic error

Copy this into your coding agent in a Semantica checkout. Add a sentence you think Semantica gets wrong, or let the agent find one.

```text
Read CONTRIBUTE.txt and the README for Steward (https://github.com/richardsondx/steward).
Follow its review workflow to reproduce one semantic error, add a regression
test and prepare a pull request. Show me the change and ask before publishing it.
```

The [contributor guide](CONTRIBUTE.txt) follows [Steward’s review workflow](https://github.com/richardsondx/steward). A useful report includes the source, proposed interpretation and a concrete case where it fails. Every confirmed semantic failure should become a permanent regression test.

```bash
python -m pip install pytest ".[dev]"
python -m pytest -q
```

### Extend Semantica to other jurisdictions

Canadian law is our focus and reference implementation. We welcome independent projects for other jurisdictions. **Start a separate repository that depends on Semantica.** Your team owns the sources, interpretations, legal review and updates. A permanent fork means maintaining a second copy of the engine.

We welcome upstream fixes to the shared checker, reusable LawLib primitives and extension interfaces. Keep local statutes, judgments, language rules and benchmarks in your project. [See the extension guide and runnable example](docs/JURISDICTIONS.md).

Replace the two placeholders and copy this prompt into your coding agent.

```text
Read CONTRIBUTE.txt and docs/JURISDICTIONS.md in Semantica.
Read the README for Steward (https://github.com/richardsondx/steward).
Follow its review workflow to plan an independent project for [JURISDICTION]
using [LEGAL DATA SOURCE]. Leave the Semantica checkout unchanged.

Show me the scope and proposed location before editing. Pin the Semantica
revision. Start with one provision and any decisions needed to interpret it.
Document the source, language, effective dates, assumptions and dependencies.
Reuse the checker and applicable LawLib definitions. Test a competing reading,
a counterexample and a case that must be declined.

Report technical results and legal review separately. Identify who will
maintain the project. Propose any reusable upstream fix separately.
Ask before creating a public repository, pushing or opening a pull request.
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
