# SSVB-1000 · PASS

![Formal comparison results](coverage.svg)

900 correct decisive answers out of 1,000 enrolled. The target was 750. 100 justified abstentions earned no credit. Other uncredited outcomes numbered 0.

| Family | Correct agreements | Correct refutations | Justified abstentions | False verifications | False refutations | Credit / 100 |
|---|---:|---:|---:|---:|---:|---:|
| Numerical limits | 50 | 50 | 0 | 0 | 0 | 100 |
| Eligibility | 50 | 50 | 0 | 0 | 0 | 100 |
| Exceptions | 50 | 50 | 0 | 0 | 0 | 100 |
| Time conditions | 50 | 50 | 0 | 0 | 0 | 100 |
| Obligations and prohibitions | 50 | 50 | 0 | 0 | 0 | 100 |
| Permissions and discretion | 50 | 50 | 0 | 0 | 0 | 100 |
| Cross-references | 50 | 50 | 0 | 0 | 0 | 100 |
| Competing readings | 50 | 50 | 0 | 0 | 0 | 100 |
| Amendments | 50 | 50 | 0 | 0 | 0 | 100 |
| Ambiguity | 0 | 0 | 100 | 0 | 0 | 0 |

## Baselines on the same inputs

| Method | Correct decisive answers / 1,000 |
|---|---:|
| Semantica | 900 |
| Same set of decimal numerals | 449 |
| Always accept | 450 |
| Always decline | 0 |

## Scope and audit

1,000 synthetic problems and 0 external problems across ten families.
These are finite comparisons of supplied formal expressions. The domain can omit real possibilities. Changing a premise can change the outcome. The families share a grammar and may share generation mechanisms. A population confidence interval would be misleading. Zero observed errors cannot prove soundness.

See the [frozen protocol](../PROTOCOL.md) and [disposable integrity checks](../proof.py). The score counts every enrolled problem. An ambiguous problem contributes zero even when correctly identified.

### Observed output states

- AMBIGUOUS · 100
- REFUTED · 450
- VERIFIED · 450

### What changed in the faulty proposals?

| Edit | Count |
|---|---:|
| Connective | 94 |
| Exception | 16 |
| Force | 42 |
| Omission | 94 |
| Polarity | 101 |
| Threshold | 103 |

## Where does one word matter?

![Four combinations change after reversing a condition](example.svg)

In 12 faulty proposals, the answers differed in at most 1% of their declared combinations. This follow-up example was selected after scoring for having the lowest disagreement rate. It illustrates why checking only a few examples can miss a fault.

In synthetic amendment problem `d75c590422634905fd1858f3`, the rule excludes a vested case with a provisional extension. The rewrite excludes a vested case with a non-provisional extension instead. On day 32, notice was given, the filing was pending and an extension was in effect. The case was vested and not provisional. There was no waiver, renewal or new filing. The original rule returned yes and the proposal returned no.

The domain samples days 31, 32, 34, 35 and 36. It says nothing about other days. The witness is sufficient to disprove equivalence. The ratio of grid cells is not a probability.

### Reference labels

- AMBIGUOUS · 100
- REFUTED · 450
- VERIFIED · 450

## How the result was checked

The runner and grading rules were frozen at `255f587`. A separate agent specified the synthetic policies and a bit-set oracle before sampling. The custodian discarded 1,684 draws under fixed eligibility and diversity filters. The 1,000 retained specifications use 50 shared mechanisms and define 1,467,936 combinations of facts in total. Each specification counts once.

The prediction file was locked before the coordinator received labels. A fresh verifier reproduced the sealed sample and independently evaluated the original rules and expressions. It checked 408 truth-value differences, 42 changes in the force of a rule and 100 witnesses of conflicting readings. An extra similarity check flagged 22 pairs after removing rule details. None matched when polarity, test type, direction and force were retained.

The 100 ambiguous cases set a ceiling of 900 credits. No outside organization audited the study. Agents ran in separate contexts on a shared machine, without an external timestamp or enforced file isolation. The original evidence and independent audit script are held locally. The repository alone cannot reproduce the sealed sample.

### Run commitments

- `freeze.json` SHA-256 `aaf76e53ece693d985ea5ccf1e4c3cbaf37cfa203cc0ef997f56e72b932577d6`
- `sealed/hashes.json` SHA-256 `e952392303b6f1fedb242768ba774e429917adc7247c48753d049e04d99514f7`
- `predictions.jsonl` SHA-256 `7ed94466145a4df2916fd136f1c1780282d3b7bdd8d5405f1db1eb5057265c5f`
- `score.json` SHA-256 `a42eb484d04f364e766aedc31a955ba47a818d5a09f2182c5d5ee79f4db1fc78`
- `verdict.json` SHA-256 `fa5a1bb29bdfca7c759f8d1916eb777abb4a95c2072434327672e647aadab93a`
