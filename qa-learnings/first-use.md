# Semantica first-use review
December 18, 2026 · Local preview · No deployment

**The biggest risk was an answer about the wrong facts or an incomplete rule set.** The baseline treated “sealed” and “not sealed” as independent and selected both. It showed a conflict that a lawyer might attribute to the rules. A separate path silently carried only the first of two rules into the reader. Both problems appeared with ordinary text outside the example library.

| Persona and task | Baseline | Revised | Main friction |
| --- | ---: | ---: | --- |
| Student checking conditions and exceptions | 8/12 | 12/12 | Where to begin, how to restate a question and which facts were assumed |
| Lawyer challenging an argument | 5/12 | 12/12 | Impossible combinations, lost premises and an ambiguous result scope |
| Computational law expert assessing reuse | 8/12 | 12/12 | Sharing rejected models and moving complete rule sets |
| Citizen reading a contract | 5/12 | 12/12 | Long pastes, “shall”, unconditional duties and assumed facts |
| **Total** | **26/48** | **48/48** | **22 failed checks across nine groups below** |

## Fix priorities and failure analysis

Ranked by potential for a misleading conclusion, then by frequency. Counts refer to failed checks, including repeated checks of the same behavior. User reactions are hypotheses.

| Priority | Observed failure | Why it matters | Local change |
| --- | --- | --- | --- |
| P0 | Explicit opposites produced a conflict (1) | The app could make both facts true together. | Decline exact X / not X labels and explain why. Other labels still vary independently. |
| P0 | A two-rule transfer dropped the second premise (2) | The one surviving rule could look uncontested. | Transfer all matched rules on that side. Label single-line fallback as checking that line alone. |
| P0 | Long contract paste cut off at 800 characters (1) | The missing tail could contain an exception. | Retain the entire input, show its length and block review, export, saving and sharing until shortened. |
| P1 | Default Yes or No looked established (3) | A visitor could mistake a sample case for a fact about them. | Label the case hypothetical, repeat the condition state, collapse the extra assumption and explain “only if”. |
| P1 | Invalid comparisons enabled Share (4) | Someone receiving a link might expect a checked result. | Disable Share when parsing fails. Leave editable drafts available. |
| P1 | The opening screen required replacing sample policies (3) | A visitor with one sentence might assume a revision was required. | Open an empty rule checker with direct paths to a claim, a comparison and Logic Lab. Keep #diff available. |
| P2 | Direct questions produced generic feedback (3) | Users needed to identify a rule before asking about a fact. | Ask for the underlying rule and offer the builder. |
| P2 | Compound conditions produced generic feedback (3) | Splitting an AND into two sufficient rules changes the logic. | Explain the limit and how to represent a joint condition as one fact. |
| P2 | “Shall” and unconditional duties lacked a recovery path (2) | Rewriting could change the duty or invent a condition. | Explain the interpretation choice and point unconditional duties to Test a claim. |

## What still needs validation

1. **Check feasibility of combined facts.** The guard catches literal leading “not” pairs only. Paraphrases such as “open” and “closed” remain independent. Let users specify mutually exclusive facts before searching for conflicts.
2. **Test comprehension with people.** Ask a first-time reader to explain why owner consent alone gives no permission in an “only if” model. Ask a lawyer to select the intended hypothesis before reading a counterexample. Observe unaided first clicks and recovery time.
3. **Support traceability for longer work.** Preserve the original clause next to a rewrite, show omitted context and link results to source spans. This build still checks bounded patterns. It does not settle legal meaning, establish real facts, or verify contracts as a whole.

## Method and limits

The baseline used c422557 in a separate checkout. The deployed HTML, CSS and JavaScript were byte-compared with the local baseline. Both versions ran on loopback with the optional AI helper off. The local companion served the final measured runs after a static server produced intermittent loading errors. A preliminary retest hit a 2.2-second automation timeout. The final suite allowed 10 seconds per operation.

The [runner](../web-tests/first-use.cjs) covers 48 scenarios, each run before and after. Every scenario opens the root in a clean Chromium context. Each persona has six 1366×900 and six 375×812 viewports. These are simulated tasks with scripted navigation. The counts measure assertions, not people, time to learn or a probability of success. Three entry checks inspect the starting screen before typing. Other checks use the necessary controls even if those controls were difficult to discover. Correct rejection with a useful next step counts as success. A Lean download check inspects source and does not compile a proof. The separate interpreter, live API, other browser engines and real client documents were outside this run.

[Original page](preview/before.png) · [New page](preview/home1280.png) · [Contract result](preview/check1280.png) · [Mobile entry](preview/home375.png) · [Mobile result](preview/check375.png)

## Scenario log

### Student

| # | Width | Input or intended input | Check | Before | After |
|---|---:|---|---|---|---|
| 1 | 1366 | If the kiln cools, apprentices may unload ceramics. | Start with a blank clause field before typing | **Fail** | Pass |
| 2 | 375 | If the bell rings, pupils must return goggles. | Yes → Required | Pass | Pass |
| 3 | 1366 | Trainees can borrow calipers if the tutor agrees. | No → Not specified | Pass | Pass |
| 4 | 375 | Candidates may resit only if fees clear. | No → Forbidden | Pass | Pass |
| 5 | 1366 | If lab work is waived, students need not submit sketches. | Yes → Excused | Pass | Pass |
| 6 | 375 | Can I retake the optics quiz? | Identify a question and offer a builder | **Fail** | Pass |
| 7 | 1366 | If I pass algebra and physics, I may enroll. | Explain the compound condition limit and offer a builder | **Fail** | Pass |
| 8 | 375 | When fog lifts, cadets can sail. | Identify hypothetical facts before the alternative | **Fail** | Pass |
| 9 | 1366 | If registered, pupils may use lockers.<br>If suspended, pupils cannot use lockers. | Display a conflict for the selected facts | Pass | Pass |
| 10 | 375 | Absence is uncommon. | Set observed rate to 8% and see agreement | Pass | Pass |
| 11 | 1366 | If certified, pilots can glide.<br>Gliding is fun. | Show recovery without sharing or proof | Pass | Pass |
| 12 | 375 | Scholars may appeal if and only if marks change. | Yes then No → Permitted / Forbidden | Pass | Pass |

### Lawyer

| # | Width | Input or intended input | Check | Before | After |
|---|---:|---|---|---|---|
| 1 | 1366 | If the bond lapses, trustees must notify creditors. | Start with a blank clause field before typing | **Fail** | Pass |
| 2 | 375 | A licensee may assign rights only if consent arrives. | No → Forbidden | Pass | Pass |
| 3 | 1366 | A licensee may waive notice only if counsel agrees. | Yes → Not specified | Pass | Pass |
| 4 | 375 | If subpoenaed, clerks must disclose notes.<br>If privileged, clerks cannot disclose notes. | Display a conflict for the selected facts | Pass | Pass |
| 5 | 1366 | If audited, agents must retain logs.<br>If released, agents need not retain logs. | Display a conflict for the selected facts | Pass | Pass |
| 6 | 375 | Does a late objection defeat the lien? | Identify a question and offer a builder | **Fail** | Pass |
| 7 | 1366 | If fraud or duress occurs, sellers may rescind. | Explain the compound condition limit and offer a builder | **Fail** | Pass |
| 8 | 375 | Unless the order expires, counsel must preserve exhibits. | Identify hypothetical facts before the alternative | **Fail** | Pass |
| 9 | 1366 | If sealed, counsel may inspect records.<br>If not sealed, counsel cannot inspect records. | Decline or flag contradictory facts | **Fail** | Pass |
| 10 | 375 | If served, must attend hearing. | Find a counterexample to the initial claim | Pass | Pass |
| 11 | 1366 | The grantor shall register title. | Explain rejection and disable Share | **Fail** | Pass |
| 12 | 375 | If bonded, dealers may import ore.<br>If barred, dealers cannot import ore. | Carry both rules into the reader intact | **Fail** | Pass |

### Expert

| # | Width | Input or intended input | Check | Before | After |
|---|---:|---|---|---|---|
| 1 | 1366 | If units >= 42, must inspect pumps.<br>→ If units > 42, must inspect pumps. | 1 of 3 | Pass | Pass |
| 2 | 375 | If days > 8, must purge logs.<br>→ If days >= 9, must purge logs. | Same decisions | Pass | Pass |
| 3 | 1366 | [3] If wet, must seal crates.<br>[3] If hot, need not seal crates.<br>→ If wet, must seal crates.<br>If hot, need not seal crates. | 1 of 4 | Pass | Pass |
| 4 | 375 | If depth > 1.5, must log dive. | Explain rejection and disable Share | **Fail** | Pass |
| 5 | 1366 | If paid, must ship crate.<br>If paid, must send receipt. | Explain rejection and disable Share | **Fail** | Pass |
| 6 | 375 | If miles, must rest.<br>If miles > 80, must rest. | Explain rejection and disable Share | **Fail** | Pass |
| 7 | 1366 | If insured, must archive bills. | Find a counterexample to the initial claim | Pass | Pass |
| 8 | 375 | If power drops, routers must restart. | Download Lean containing the action | Pass | Pass |
| 9 | 1366 | If armed, sensors may transmit. | Reopen a shared link with No selected | Pass | Pass |
| 10 | 375 | If enabled, nodes may replicate.<br>If isolated, nodes cannot replicate. | Carry both rules into the reader intact | **Fail** | Pass |
| 11 | 1366 | If weight >= 24, must flag cargo.<br>→ If weight >= 25, must flag cargo. | Explain representative input regions | Pass | Pass |
| 12 | 375 | If authorized, inspectors must inspect aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa. | Avoid horizontal page overflow | Pass | Pass |

### Citizen

| # | Width | Input or intended input | Check | Before | After |
|---|---:|---|---|---|---|
| 1 | 1366 | If plumbing fails, owners must arrange repairs. | Start with a blank clause field before typing | **Fail** | Pass |
| 2 | 375 | Renters cannot sublet unless owners agree. | Yes → Not specified | Pass | Pass |
| 3 | 1366 | Renters cannot repaint unless owners agree. | No → Forbidden | Pass | Pass |
| 4 | 375 | If the parcel arrives late, buyers may cancel. | Yes → Permitted | Pass | Pass |
| 5 | 1366 | Can my gym charge a cancellation fee? | Identify a question and offer a builder | **Fail** | Pass |
| 6 | 375 | If rent is late and notice is sent, owners may charge interest. | Explain the compound condition limit and offer a builder | **Fail** | Pass |
| 7 | 1366 | The customer must return equipment. | Identify the missing condition | **Fail** | Pass |
| 8 | 375 | If a leak occurs, the landlord shall repair pipes. | Explain the interpretive choice before using must | **Fail** | Pass |
| 9 | 1366 | If a booking expires, guests must vacate. | Identify hypothetical facts before the alternative | **Fail** | Pass |
| 10 | 375 | If approved, renters may renew. + “Additional terms apply.” × 36 | Retain all 896 characters, explain limit and disable Share | **Fail** | Pass |
| 11 | 1366 | A refundable security deposit. | Build a replacement rule and show a result | Pass | Pass |
| 12 | 375 | If stolen, renters must notify police.<br>If damaged, owners must replace locks. | Show recovery without sharing or proof | Pass | Pass |
