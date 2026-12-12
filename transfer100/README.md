# Transfer-100 · preregistration

Freeze the Semantica implementation at 03bb6de before downloading the sample. The collector pins Justice Canada's [XML archive](https://github.com/justicecanada/laws-lois-xml/tree/37bd482b1bbcff2da542853f6b14c7cf5b6f836f). In a checkout with baseline history, run `python transfer100/collect.py /tmp/sem-acts`. Verify Git blob IDs. Take the first 100 distinct eligible English Acts by seeded hash, one XML body Text ending in a period with a digit-based day count per Act. Exclude prior benchmark Acts, titles and passages found in scanned baseline text files and duplicate number-normalized passages. Stop if insufficient. Never replace an example based on performance.

This is held-out document transfer within a single drafting family. Related issues, phrasing and unseen exposure outside the scanned files cannot be excluded. No claim of 100 unrelated legal issues or model training isolation.

Report strict whole-input recognition, compositional comparison presence, opacity and refusals over all 100. Compare decimal day counts in text with day comparisons in the output. Do not award semantic credit for extracting a number. Separately test an explicitly stipulated inclusive elapsed-day cap for each first number by comparing it with equivalent and off-by-one expressions at zero and around the boundary. Report all abstentions, failures and errors. This second task tests the supplied formalization only. No legal outcomes are labeled. Publish the first measurement before tuning. Retire the sample to regression use after opening.

## First measurement

![Document transfer results](../assurance/results/transfer.svg)

The sampling commit was `d45c5bc`. The implementation and selection rules were frozen before collection. The executable scorer was written after collection and committed with the first results at `f741db0`. This was an internal run. There was no independent custodian. Treat these examples as public regression data from now on.

| Question | Result |
|---|---:|
| Did the strict grammar recognize the whole passage? | 0 of 100 |
| Did the flexible reader find any comparison? | 51 of 100 |
| Did its day comparisons contain exactly the written day counts, including repetitions? | 49 of 100 |
| Did it return an expression without a comparison? | 5 of 100 |
| Did it decline the passage? | 44 of 100 |
| Did it flag an opaque clause? | 49 of 100 |
| Did the runner encounter an exception outside normal refusal? | 0 of 100 |

The 49 number matches and the 49 opacity flags are independent counts. The second passage, from the Indian Oil and Gas Act, illustrates why the starting event and a potential extension matter even when the number is recovered. See [the passages and pinned XML links](sample.json) and [the expressions and witnesses](first.json).

The separate controlled task stipulates that an elapsed day count d must satisfy d ≤ N. At the nonnegative points among 0, N−1, N and N+1, the checker accepted d < N+1 in 100 runs and refuted d < N with witness N in 100 runs. Only 12 distinct first numbers occurred. Thirty days appeared 28 times, 15 days appeared 20 times and 90 days appeared 18 times. These are not 100 independent legal judgments.

## Reproduction

Run `python -m transfer100.run` from the project root. This offline command checks every row against the first measurement. The assurance job repeats it and pins the input bytes. To audit collection, rerun the collector in a separate full checkout and compare sample.json with the committed copy. Text nodes can be fragments. Titles and passages are filtered by normalized strings, not semantic similarity. A number written in words, an exception elsewhere or a date calculation may evade these checks.
