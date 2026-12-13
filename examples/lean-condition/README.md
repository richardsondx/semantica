# The subtraction challenge

Run these commands from the repository root with elan and the pinned Lean 4.36.0 installed. Review Lean inputs before compiling them.

```sh
d=examples/lean-condition
python tools/lean_bridge.py "$d/source.txt" "$d/Model.lean" elector --replay "$d/Model.json"
python tools/lean_bridge.py "$d/source.txt" "$d/Fault.lean" elector --replay "$d/Fault.json"
```

Both replays should pass. The first verifies a positive verdict. The second verifies a **refutation**. The fault admits a 17-year-old because Nat subtraction saturates at zero.

Each stored result carries `lean-condition/2` evidence. The evidence records a typed translation proof. The proof states that the Lean declaration and its typed SIR form agree on every input. A positive verdict adds a second proof. The second proof states that the typed SIR form and the grounded reference agree on every input. The recorded scope is `universal-lean-checked`.

Each stored result also carries a Lean certificate under `lean_certificate`. The certificate records the declaration fingerprint, the dependency fingerprints, the typed SIR, the proof script, and the axiom report. An independent verifier checks a certificate without the bridge:

```sh
python -c "import json; print(json.dumps(json.load(open('$d/Model.json'))['lean_certificate']))" > /tmp/model-cert.json
python tools/verify_lean_certificate.py /tmp/model-cert.json "$d/source.txt" "$d/Model.lean" elector
```

The verifier accepts the Model certificate and the Fault certificate. It rejects a certificate whose proof statement, declaration, dependencies, binders, domain, or axiom report changed.

To issue a fresh result, omit the replay flag and its filename. The bridge exits zero for VERIFIED and returns a nonzero exit code for the faulty model.
