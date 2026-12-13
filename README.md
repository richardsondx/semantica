<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
  <img alt="semantica" src="docs/brand/lockup-light.svg" height="44">
</picture>

**Verify what you mean.**

[![ci](https://github.com/richardsondx/semantica/actions/workflows/ci.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/ci.yml)
[![certificates](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml)
[![license](https://img.shields.io/github/license/richardsondx/semantica?color=111111&labelColor=111111)](LICENSE)
[![release](https://img.shields.io/github/v/release/richardsondx/semantica?color=111111&labelColor=111111)](https://github.com/richardsondx/semantica/releases)

**Meaning should be verifiable.** Semantica aims to make semantic reasoning machine-checkable. A lawyer, an AI or a court can propose a reading. Another reader can inspect the premises, test a rival interpretation and produce a concrete case where the two disagree.

## What VERIFIED means

Given a source, a declared interpretation and a candidate, Semantica checks whether they agree under explicit assumptions. A standard certificate covers the stated domain. A successful Lean bridge result also includes a proof for all inputs of the supported Lean declaration. Both depend on the interpretation rules. The choice of legal meaning remains open to review.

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

- General prose. Most real statutory text is refused; the measured coverage is in the evaluation section below
- The expression CLI accepts Lean-style syntax as SIR shorthand. It does not compile Lean. Use the bridge below for a claim about a real declaration. It requires a trusted standalone module, supported Nat, Int or Bool parameters, and a successful translation proof. Division, unsupported types and unproved translations are refused.
- Automatic discovery of permissions, negation, applicable canons, legal priority, precedent and amendment histories. Declared context can be tested separately.
- The elaboration bridge (tools/lean_bridge.py) lowers constructs from the term Lean itself elaborated: helper definitions unfolded, let bindings substituted, conditionals case-split, linear arithmetic normalized, structure projections named, bounded Nat quantifiers expanded. Higher-order and non-linear constructs remain outside, and are reported by name
- Grounding of permission or negated sources, and amendment versioning beyond the declared non-retroactivity checks. Statutory priority, canons of construction, and precedent are not grounded from prose. They enter only as declared data: a context, a canon file, or an authority graph with named tiers and dates. Open-textured standards and discretion stay refused

Full detail: [docs/SCOPE.md](docs/SCOPE.md).

## Why Semantica?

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

The [four-stage report](benchmark_sclb/RESULTS.md) covers 2 controls and 13 development fixtures, including seven refusal probes. The 20 validation and 60 frozen holdout cases await independent bundles. Two public [phrase probes](benchmark_sclb/README.md) are reported separately. The current fixtures rejected 15 of 15 certificate attacks. Stage 4 also exercises other challenges, counted separately from certificate attacks.

The six-case AI pilot originally scored 5/6 for AI alone and 3/6 for each tool arm. The scorer rejected two correctly intended abstentions in each tool arm. The [corrected offline rescore](benchmark_sclb/arm_outputs/pilot_v2_rescore.json) gives all three 5/6 on the same replies. In the Semantica arm two replies abstained, one wrong reading was refuted and three correct readings passed the kernel. Only two had a verified certificate. This sample cannot establish an accuracy advantage. Run `python benchmark_sclb/pilot_metrics.py` for the breakdown.

```bash
python benchmark_sclb/run_sclb.py
```

The smallest case of the same failure is in the demo: a rule that says "at least 18 years old", formalized as `must(age > 18)`, which excludes every 18-year-old the rule includes. `semantica demo` refutes it with the counterexample age 18, then verifies the corrected `must(age ≥ 18)` and issues a certificate anyone can verify offline.

## Quickstart

```bash
pip install .
semantica demo
```

Run the built-in demonstration to see a rejected formalization, its counterexample, a corrected formalization and a verification certificate.

No API key required for the demonstration. No LLM is used anywhere in the verification path.

## Evaluation and reproducibility

- **1680 automated tests** in the suite; **1680 of them run in CI** on Python 3.10 to 3.12 on every commit. CI installs Lean via elan, so the Lean bridge tests and the Lean kernel model tests run there too.
- Property fuzzing (Hypothesis) and the SMT backend tests run in CI. CI also runs the Z3 cross-check tool against the kernel: 96 model pairs, 0 disagreements.
- The kernel's decision procedure is modelled in Lean 4 (lean/SemanticaKernel.lean) over an integer model of the SIR core, modality and decision lists included, with soundness, counterexample validity, and non-vacuity proved inside Lean's own kernel, no `sorry`. The Python code itself is not verified; the model is the design, proved.
- Curated benchmark (benchmark/): 32 of 32 entries pass. 13 entries ground, 19 are adversarial refusals, and 20 faulty mutations are all refuted. Expectations were committed before the first run; the baseline run and the final run are both in git history.
- Previously preregistered statutory development corpus (benchmark100/): 139 real Canadian federal provisions, each with a GROUND or REFUSE prediction written from reading the text and committed before the run. Result: 2 of 139 grounded (coverage, after the stage 1 rule growth), 137 refused, 138 of 139 predictions match the observed routing (always refusing also matches 138 predictions), 0 false accepts, 6 of 6 mutations on the grounded provisions refuted. The grounded provisions are the Canada Elections Act s. 3 (English; its French text grounds to the identical reference) and Canada Pension Plan s. 44(1)(d)(i)(A), grounded since stage 1 added the "has reached N years of age" form.
- Canadian law pilot (use-cases/lean-canadian-law/): 2 of 5 real provisions grounded (the Elections Act in English and French); 3 of 5 refused.
- Canadian Legal Benchmark (benchmark_sclb/): 100 Supreme Court of Canada cases in a pre-registered manifest, with 60 holdout entries locked by hash. Fifteen cases are populated today. Stage 1 passes 15 of 15 populated cases, stage 2 passes 14 of 14, stage 3 passes 11 of 11, and stage 4 passes 15 of 15. Seven of seven refusal cases refuse at stage 1. False verifications accepted: 0. Invalid certificates accepted: 0.
- A README sync test (tests/test_readme_sync.py) runs in CI and fails the build if the numbers on this page drift from the register, the grounding rules, or the collected test counts.
- Contributor architecture: `lean/LawLib/` is a Lean 4 package of shared legal primitives (time, money, deontic force, defeasible priority, Canadian status predicates) that builds with no `sorry` on Lean v4.36.0; a transitive axiom gate allows only `propext`, `Classical.choice`, and `Quot.sound`: the elaboration bridge rejects any definition whose transitive axioms go beyond those three, and `tools/check_statutes.py` applies the same gate to every statute file. Grounding constructs are also declared as data in `rules/<lang>/*.json` packs (premises, positives, negative traps, and mutations, run by `semantica/rulepacks.py`), formalized sections live in `statutes/` with source-pinned meta files checked by `tools/check_statutes.py`, and deceptive clauses live in `traps/` as zero-code JSON fixtures. CI builds LawLib, checks every statute file, and runs every pack and trap on every pull request.

## Independent audits

Two external audits of this repository were run in December 2026, plus two judge passes by Gemini 4 Neon (first result FAIL, second PASS WITH FINDINGS). Every reproduced defect was fixed with regression tests. The audit responses, including what remains open, are [docs/criticisms/AUDIT-RESPONSE.md](docs/criticisms/AUDIT-RESPONSE.md) and the judge reports in docs/. The published criticisms of formalizing law in Lean are collected in [docs/criticisms/REGISTER.md](docs/criticisms/REGISTER.md), each with Semantica's verdict on itself: 21 answered, 16 partial, 0 open gaps.

Compositional grounding (rule C1, semantica/compositional.py) uses named conditions and opaque predicates. It grounds clause by clause, carries any ungrounded remainder of a clause as Opaque instead of dropping it, and refuses provisions carrying a printed open-texture blocker term (reasonable, adequate, sufficient, satisfied that, fraudulent, infirmity, and more) or conflicting modalities. Declared phrase maps (semantica/phrase_maps.py) standardize predicate names, blank rule heads and subjects as scaffolding, name interval variables, and declare conditional heads whose claim form is a disjunction or an unless. On [139 development provisions](benchmark100/COMPOSITIONAL.md) it finds at least one grounded condition in 60 (50 classified grounded and 10 partly grounded), with 39 opaque-only and 40 refused, against 2 of 139 for the strict pipeline alone. The [local mutation benchmark](benchmark100/CLIMB.md) passes 53 of 80 deterministic models: the pre-registered faithful model must verify and every mutation must be refuted. Twenty of those 53 trigger the external scope guard. Three provisions are not verified at the climb standard, each for a named reason: oas-s12-1 has a model that covers one case of a three-case text; cpp-s8 has a harvested text that ends before the second limb of its formula; cc-s787 grounds with no model, because its text states a calendar duration and no model is registered for it. clc-s206 also grounds now, after the subordinate-clause modality fix on main, and sits at not-verified in the climb. No mixed or open_or_delegated provision is grounded, partly grounded, or carries a grounded condition. An opaque-only reference is not semantic coverage of a provision's substance. A local match does not establish the effect of a whole statute. Phrase maps were developed on this corpus. These numbers measure development coverage, with no estimate for unseen legislation. The head-to-head comparison against direct LLM reading has run at pilot scale, and its record is in benchmark_sclb/ and in register entry 14. The first pilot used the old harness on 4 cases with Gemini 4 Hydrogen: AI alone scored 2 of 4, AI with Lean scored 1 of 4, and AI with Semantica scored 0 of 4, because the model declined the formal part in all four cases and said the prompt never specified the expression syntax. The harness was fixed, and the second run covered 6 cases. As run, AI alone scored 5 of 6, AI with Lean scored 3 of 6 with 1 false verification, and AI with Semantica scored 3 of 6 with 0 false verifications. The scorer was then fixed to treat a stated abstention as an abstention, and an offline re-score of the same replies, with no new model calls, gave 5 of 6 for all three arms. The false verification counts did not change: 1 for AI with Lean, 0 for AI with Semantica. At 6 cases no paired difference is significant, and no comparative accuracy claim is made.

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

- `tools/lean_bridge.py source.txt Model.lean symbol` checks a standalone Lean declaration. Both bridge entry points now require elaboration and proof.
- The elaboration path, `check_lean_model_elaborated` in the same tool, goes further: the file is built by the real Lean toolchain (v4.36.0) in a throwaway Lake project, and lean/export, a Lean program in this repo, lowers the elaborated definition: helper definitions unfolded, let bindings substituted, if/then/else case-split, linear and rational arithmetic normalized (1.5 * rate ≥ 200 lowers to rate ≥ 400/3), structure projections named (p.age, p.citizen), and bounded Nat quantifiers expanded over their range. The Lean version is recorded in every result. Non-linear and higher-order constructs are UNSUPPORTED, named.
- `tools/smt_crosscheck.py`: compares the exhaustive kernel against a Z3 encoding on the benchmark corpus plus generated expression pairs, and replays every SMT witness through direct evaluation.
- Optional dependencies: `pip install ".[smt]"` for z3-solver, `pip install ".[dev]"` for z3-solver plus Hypothesis (the fuzz tests). The package itself has no required dependencies.

## Guarantees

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
