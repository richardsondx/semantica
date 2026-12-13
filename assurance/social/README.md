# Semantica figures

Open a PNG and download the original at 1200 × 630. Include the [methods](../README.md) with any benchmark claim.

| Figure | Suggested caption |
|---|---|
| [Release summary](summary.png) | Software checks on five controlled patterns, including reproduction in a fresh checkout. |
| [Age test](election.png) | Changing “at least 18” to “over 18” excludes exactly the people aged 18. |
| [Workflow](workflow.png) | A person or an AI proposes a reading. Semantica tests its consequences under stated assumptions. |
| [Rizzo](dispute.png) | One bankruptcy scenario separates two readings of who ended the employment. |
| [Controlled errors](outcomes.png) | We tested correct rewrites and deliberate errors on five rule patterns. |
| [Statutory coverage](coverage.png) | A local match can still leave an exception unresolved. These are public development examples. |
| [Transfer-100](transfer.png) | Finding a deadline in a new Act can leave its exceptions unresolved. |
| [SCLB-100](sclb.png) | 15 staged examples and 85 four-stage simulations. No blind court outcomes scored. |
| [Software checks](checks.png) | We compared implementations, altered certificates and injected defects. |

After updating the canonical SVGs, run `python -m pip install resvg-py==0.5.0` then `python tools/export_social.py` from the repository root. Review font rendering before committing. The [hash list](hashes.json) pairs the published files with their SVG inputs. Platform fonts can change PNG bytes.

## Release summary

The summary is a separate snapshot. Capture a successful `python -m pytest -q` log and a fresh checkout’s `python -m assurance.run --output /path/to/new-run` log, then run the following from the repository root.

```sh
python -m tools.release_card /path/to/pytest.log /path/to/assurance.log /path/to/new-run
```

The exporter checks the logs and compares the fresh data with the checked-in measurements. The publisher is responsible for running the two commands on the same revision in the described environments. This is local reproduction, not independent third-party attestation.
