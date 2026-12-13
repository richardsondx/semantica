# SCLB-100: the Semantica Canadian Legal Benchmark

![Cases tested and split coverage](../assurance/results/sclb.svg)

[What the stages measure](../README.md#canadian-legal-benchmark-sclb-100) · [Results by case](RESULTS.md)

## Run the 100 case tests

From the repository root with the development dependencies installed, run

```sh
python -m pytest tests/test_case_coverage.py -v
python -m pytest tests/test_case_coverage.py -k sclb-006 -v
python benchmark_sclb/run_sclb.py
```

The first command runs one test for every registered ID plus four checks that reject invalid scenarios. The second selects a single case. The third rebuilds the [case explorer](RESULTS.md#case-explorer).

| Evidence | IDs | What counts as success |
|---|---:|---|
| Staged fixtures | 15 | Pass the applicable tests of readings, refusal, context, authority or tampering. Includes two controls and thirteen development examples. |
| Four-stage simulations | 85 | Reproduce a supplied disagreement on two rules, find agreement elsewhere and check the declared domain, exception, precedent and tampering tests. |

The [scenarios](scenarios/) take their topics from the [manifest](manifest.json). Each row supplies the case number, a hypothetical question, readings A and B, facts and expected answers (1 for yes, 0 for no). These are invented alternatives for software testing. They contain no quotations or reference decisions. A judgment such as reasonableness is a supplied fact. A hypothetical attached to a refusal topic does **not** test whether the original question should be refused.

The [scenario runner](hypotheticals.py) compares both readings with a separate Boolean evaluator at every assignment. It checks the exhaustive kernel and Z3 witnesses, asks the ambiguity checker for a separating case and removes a declared variable to test refusal. It reports which single fact changes restore agreement. Agreement between implementations does not validate the modeling choices.

### Four stages of each simulation

1. Find a disagreement on the supplied facts and compare the readings across every combination of facts.
2. With no canon applied, require no selection. Add a hypothetical rule excluding exactly the supplied facts and apply the statutory scheme canon. Only the reading that said no at those facts should survive.
3. Assign the survivor to a fictional lower authority and its rival to a later higher authority. Test the day before and the day of the higher decision. Remove the higher node and require the lower reading to return.
4. Check an intact context and authority chain, then change the sibling text and the recorded winner separately. Both edits must be detected.

These tests deliberately construct the conflict and select the exception using the supplied witness. They measure sensitivity to premises. They cannot establish which exception or precedent belongs in a real dispute.

## Split integrity

The original split remains 2 controls, 18 development, 20 validation and 60 holdout cases. [HOLDOUT_LOCK.json](HOLDOUT_LOCK.json) still pins the original entries. The hypothetical track uses public challenge descriptions, including the 20 validation and 60 holdout topics. **Treat all 100 topics as exposed.** No blind outcome was tested. Use a newly sequestered set for unseen-topic claims. When promoting a case to the staged track, remove its synthetic row from the active TSV in the same change. Missing or overlapping IDs fail the run.

## Why only 15 original fixtures?

The manifest records names, citations, issues and expected regimes. It cannot by itself tell us which words applied at the time, which facts distinguish rival readings or why a particular authority should control. The project labels three fixtures audited, five scoped models and seven operative phrases. Even the staged tests differ in depth.

| Split | Staged | Hypotheticals only |
|---|---:|---:|
| Controls | 2 | 0 |
| Development | 13 | 5 |
| Validation | 0 | 20 |
| Holdout | 0 | 60 |

Run `python benchmark_sclb/validate_bundle.py --missing` to list the development and validation gaps. The [external evaluator](blind.py) checks separately supplied bundles against the frozen manifest. A pinned list of case names cannot stand in for the required source, reference readings, effective dates, review records and expected outcomes.

### Have we measured performance on 100 unseen topics?

No. [Transfer-100](../transfer100/README.md) evaluates previously unsampled Acts within one topic family. For a broader programmatic transfer test, freeze the code, test generator, scoring rules and exclusions first. Sample new topic families from an external source after that freeze. Deduplicate against all public examples by issue, statute and rule structure. Use independently executable reference rules for mechanical questions, keep refusals and missing labels visible, and publish the first run before tuning. Record how many sampled topics lack usable reference rules. This measures transfer of formal checks. A source's absence from the repository cannot prove that an external AI never encountered it.

## Other tools

- stats.py: exact McNemar tests and Wilson intervals for
  the paired arm comparison.
- arm_runner.py: the 3-arm study harness (AI alone,
  AI + Lean, AI + Semantica). It makes no calls and records
  "not run (no credits)" until a live run is authorized.

Honesty rules: no case text is fabricated. Entries carry
text_status awaiting_historical_text_audit until a fixture
is populated from a verified text; dev fixtures that model
a case pattern on declared data are marked scoped_model,
and refusal fixtures carry operative phrases, marked
operative_phrase. The two controls are the audited Rizzo
and Bell ExpressVu examples.

## Public validation diagnostics

Run `python -m benchmark_sclb.probes` from the checkout. This deliberately reports failure if either of the two preregistered validation refusal cases fails a phrase test. The [Big M headnote](https://decisions.scc-csc.ca/scc-csc/scc-csc/en/43/1/document.do#page=2) produced an opaque label instead of the expected explicit refusal. The [Charter section 11(b) phrase](https://laws-lois.justice.gc.ca/eng/Const/FullText.html) for Cody was refused. Both tampered certificates were rejected. A separate guard now prevents a collection of opaque fallback spans from certifying itself. The first run missed one of two explicit refusals. After a general change refusing obligations whose entire content is opaque, both excerpts now trigger explicit refusals. Both are now regression tests. No case-specific blocker was added.

These two exposed excerpts test routing only. They are not independently reviewed judgments. Report them separately from unseen material and disclose this exposure in any future validation analysis. No holdout case text was used. See [the external split protocol](../docs/VERIFICATION.md#blind-evaluation) for independently reviewed bundles.
