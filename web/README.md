# Semantica Diff

[Open the workbench](https://richardsondx.github.io/semantica/) · [Test an obligation](https://richardsondx.github.io/semantica/#lean) · [Explore permission](https://richardsondx.github.io/semantica/#lab)

The local workbench opens on **Check a rule**. Start with a conditional clause and change the assumed facts. Unsupported text stays in the editor. The reader checks up to 800 characters. An exact pair like “sealed” and “not sealed” needs review because independent switches could contradict each other. Other labels can still be logically related without the reader detecting it.

For two versions of a duty, choose **Compare** (#diff). Try changing the order of the last two lines.

```text
Must file a report.
If exempt, need not file a report.
If emergency, must file a report.
```

**Compare** finds a concrete case where the obligation changes. **Debugger** explains which rules applied and which lost. **Tests** takes A as the expected decision for each row and compares B against it. Export the results to JSON or CSV. **Logic Lab** includes nine reasoning families. **Test a claim** lets you challenge an assertion and export a Lean file to check against LawLib.

## English sentences

[Try a conflict](https://richardsondx.github.io/semantica/#case/conflict). The template matcher supports up to six simple conditional rules for the same actor and action. If a rule ends at a modal such as “cannot”, confirm the proposed action or edit the text. No rule wins by order in this experiment. Permission or duty conflicts with prohibition, and duty conflicts with exemption.

In a group of rules for “you”, “you are 18” means exactly 18. You can also use “under”, “over”, “at least” or “at most” with a whole age from 0 to 999. Other conditions are yes/no labels. Matching labels share a switch and different labels are independent. A Lean export checks the active decisions and conflict status for the selected facts. It cannot establish the intended meaning of the text.

[Open the sentence reader](https://richardsondx.github.io/semantica/#case/ontario). The public page works offline after loading. Enter one simple condition and one action. Check the extracted actor, condition, action and modality. Select **Yes** or **No** to change the condition. The second column of decisions is a hypothetical additional assumption. You can also open an unrecognized line from a policy in the reader.

- “If you live in Ontario you can eat chocolate.” Treats “can” as permission. Living elsewhere leaves permission unspecified.
- “You can eat chocolate only if you live in Ontario.” Makes Ontario residency necessary. This alone gives no permission to residents.
- “Visitors cannot enter the lab unless they have a pass.” Forbids entry without a pass. Having a pass alone leaves entry unspecified.
- “This is rare.” Offers a frequency interpretation with illustrative, editable cutoffs. It cannot infer what “this” refers to or how rare is rare.

The local parser recognizes conditional permissions, duties, exemptions and prohibitions. It treats a short condition as one Boolean fact. It does not resolve pronouns or infer background facts. For a change of subject use a comma. For unsupported text use the sentence builder to restate your own assumption. The policy comparison editor still expects one obligation across its rule sets. The single-sentence proof uses standard Lean and shows consequences of your interpretation. The parser itself is not verified.

### Optional local OpenAI suggestions

The hosted page has no key entry field. Run a trusted local checkout with Node.js 22 or later. To use the local reader alone, run `node tools/local-english.mjs`. For API suggestions, set `OPENAI_API_KEY` in the server environment and explicitly start with `--openai`. For example, in zsh from the repository root, enter the key at the hidden prompt.

```sh
(
  read -rs 'OPENAI_API_KEY?OpenAI API key: '
  echo
  export OPENAI_API_KEY
  node tools/local-english.mjs --openai
)
```

Open [the local app](http://127.0.0.1:8742/#case/ontario). Choose **OpenAI · Optional interpretation** and **Send sentence to OpenAI**. The loopback server sends only the current sentence and fixed instructions and schema to the OpenAI Responses API using GPT-4.1 mini with storage disabled. API costs and OpenAI data handling policies apply. Keep sensitive data out of the input. The key remains server-side and is sent only to OpenAI. Do not publish or tunnel the helper. Stop it with Ctrl+C.

Review candidate sentences before using them. The helper can return a question or no usable result. It cannot generate executable code for the browser or trigger an automatic request when a shared link opens. Sharing an accepted rewrite sends the edited model, without the original note or chat history.

Run `node web-tests/english.mjs /tmp/English.lean` and `lean +leanprover/lean4:v4.36.0 /tmp/English.lean` to exercise the parser, simulated API and proofs without API costs.

## Write a policy

- Use one action across both versions. The action is a label. Names like `exempt` are independent Boolean facts. A name such as `age` in `age >= 18` represents a nonnegative integer. No background facts or correlations are inferred.
- Write one sentence per line. Use `Must act.` or `If registered and not exempt, need not act.` Use separate rules for alternatives. Boolean and numeric conditions can mix. Use one of `< <= = >= >` and a fixed integer up to 99999999.
- Rule priority defaults to the line's position among nonempty lines, starting at 1. Set it explicitly with a prefix like `[5]`. Higher numbers win. Opposing top rules with the same priority give a conflict. No active rule means unknown. “Need not” defeats an obligation without forbidding the action.
- Limit each policy to eight defaults, eight conditions per line, one goal and at most 4,096 combinations. Numeric representatives start at zero, every threshold and the following integer. Each comparison is constant between consecutive representatives and beyond the last one. Counts are representative cases, not population sizes.
- The language is a controlled subset of English. Review how each condition was interpreted. Unrestricted prose, multiple duties, arbitrary priority graphs and legal interpretation are outside this editor.

## Customize a Logic Lab experiment

Choose either preset to load it, then edit the examples in place. The labels describe your scenario. The switches, numbers and relations determine the logic. **Share** captures the selected experiment. **Download .lean** saves the exact model and statement.

| Family | Editable model |
| --- | --- |
| [Causal](https://richardsondx.github.io/semantica/#causal) | Define any two-input Boolean truth table and flip one independent input. |
| [Modal](https://richardsondx.github.io/semantica/#modal) | Set all nine links between three worlds, choose a starting point and select K, T, S4, S5 or KD45. |
| [Epistemic](https://richardsondx.github.io/semantica/#epistemic) | Give one observer groups of indistinguishable worlds for knowledge or a common set of plausible worlds for belief. |
| [Counterfactual](https://richardsondx.github.io/semantica/#counterfactual) | Rank three alternatives. All closest matching alternatives must satisfy the outcome. An empty selection gives no answer. |
| [Spatial](https://richardsondx.github.io/semantica/#spatial) | Set the location and size of two closed rectangles in one coordinate system. |
| [Probabilistic](https://richardsondx.github.io/semantica/#probabilistic) | Set three nonnegative integer weights and an inclusive percentage threshold. Rounded display values do not affect the result. |

An invalid frame or a distribution with zero total weight produces a rejection check. For valid, determinate scenarios the exported theorem uses LawLib's checker correctness theorem to prove or refute the corresponding proposition.

## Evidence and privacy

Evaluation runs in browser JavaScript. Share links put the inputs in a URL fragment. Anyone with the link can read them. Avoid sensitive data. Use **Share → Copy link** to send an editable snapshot. For example, [Rogers at month 36](https://richardsondx.github.io/semantica/#rogers/0/36/1) records notice at month 0, exit at month 36 and written notice on. Recipients can change the facts and send a new link. A link does not expire when you delete a draft. It cannot be revoked, and future versions of the evaluator may interpret inputs differently.

Use **Drafts → Save draft** to save a named example in local browser storage for seven days. Open or remove a draft on the same browser profile. Saving under the same name replaces the draft after confirmation and restarts its seven days. Expired drafts are cleared on the next visit or draft access. Browser storage can be blocked or cleared earlier. Drafts do not sync across devices.

The generated Lean program asks LawLib to check the selected case and, when present, a distinguishing case. Test a claim can generate a general theorem for a supported claim over at most four Boolean facts. Case proofs alone do not verify the browser engine or the interpretation of the text. The deontic lab uses a separate two-world KD model. The timeline uses LawLib's reporting example.

Save Policy.lean in the folder containing the checkout. With elan installed, use a clean checkout of Semantica at revision d0cef3b5364d9939e5e47510924af58499b96d22 and run

```sh
cd semantica/lean/LawLib
lake build LawLib.Reasoning
lake env lean ../../../Policy.lean
```

## Develop and check

From the repository root, run these commands with Node 20+ and elan.

```sh
node web-tests/test.mjs
node web-tests/generate.mjs /tmp/WebChecks.lean
(cd lean/LawLib && lake build LawLib.Reasoning && lake env lean /tmp/WebChecks.lean)
python3 -m http.server 8080 --directory web
```

GitHub Pages serves a snapshot of the web directory from the gh-pages branch. Use relative paths for assets.

## Ambiguity Explorer

[Open the explorer](https://richardsondx.github.io/semantica/#ambiguity). This is a separate, experimental English grammar. It generates candidate pairs from one input without an LLM. It does not change Semantica's certificate pipeline or issue a VERIFIED verdict.

| Construction | Example | Alternatives |
| --- | --- | --- |
| List ending | Packing for shipment or distribution | Shared purpose vs separate activity |
| Term and notice | [Rogers example](https://richardsondx.github.io/semantica/#rogers) | Terminate at any time vs at a term boundary |
| Boolean grouping | Registered and insured or exempt | Group the first or last two facts |
| Modifier | Licensed drivers and mechanics | Qualification attaches to both groups or the first |
| Negation | Not signed and witnessed | Negate one fact or the whole conjunction |
| Exception | Approved or urgent unless suspended | Apply the exception to both alternatives or the last |
| Quantifiers | Every reviewer verified a document | A potentially different document per reviewer vs one shared document |

Use single-word names or underscores. Matching ignores case and a final period. The parser recognizes whole patterns, without a dictionary of meanings. Names stand for independent facts unless repeated. Hypotheses can be linguistically implausible. Review both before using the result. Failure to match is inconclusive.

In the Oxford example, the shared reading covers packing for either purpose. The separate reading covers packing for shipment or distributing goods. Other activities are false. A driver who only distributes is one witness. Someone who only packs for distribution is a witness in the opposite direction. Inserting a comma may suggest one grouping but does not establish the legally authoritative reading.

The timing preset paraphrases section 8.1 and also accepts the English clause reproduced in [CRTC 2007-75](https://crtc.gc.ca/eng/archive/2007/dt2007-75.htm). The parser extracts initial term, renewal length and written notice in whole months. The model treats notice as a minimum and assumes a continuously renewed agreement. It excludes other termination grounds and the separate jurisdiction question. For notice in month 0, an exit in month 12 separates the two models. An exit in month 60 satisfies both. The [2006 decision](https://crtc.gc.ca/eng/archive/2006/dt2006-45.htm) and the 2007 review supply the competing readings. No French parsing or legal adjudication is performed.

### Reproduce a comparison

From the repository root with Node and elan installed, run

```sh
node --input-type=module <<'JS'
import {discover, factsFor, exportProof} from './web/ambiguity.mjs'
import {writeFileSync} from 'node:fs'
const pair = discover('Eligible or trained unless suspended.')
console.log(pair.readings, pair.diff)
writeFileSync('/tmp/Clause.lean', exportProof(pair, factsFor(pair)))
JS
lean +leanprover/lean4:v4.36.0 /tmp/Clause.lean
node web-tests/ambiguity.mjs /tmp/Pairs.lean
lean +leanprover/lean4:v4.36.0 /tmp/Pairs.lean
```

For Boolean models the exported theorem checks the complete set of disagreements by cases, or establishes equivalence. Quantifier scope uses exactly two subjects and two objects. For timing, the theorem ranges over every natural-number notice and exit month and both written-notice states. The browser controls accept months 0–9999. The separate Lean standard library file needs no LawLib checkout.
