# The subtraction challenge

Run these commands from the repository root with elan and the pinned Lean 4.36.0 installed. Review Lean inputs before compiling them.

```sh
d=examples/lean-condition
python tools/lean_bridge.py "$d/source.txt" "$d/Model.lean" elector --replay "$d/Model.json"
python tools/lean_bridge.py "$d/source.txt" "$d/Fault.lean" elector --replay "$d/Fault.json"
```

Both replays should pass. The first verifies a positive verdict. The second verifies a **refutation**. The fault admits a 17-year-old because Nat subtraction saturates at zero. The declaration includes a theorem proving this witness. Inspect the generated Lean proof obligations under `lean_evidence.proof` in each JSON file.

To issue a fresh result, omit the replay flag and its filename. The bridge exits zero for VERIFIED and returns a nonzero exit code for the faulty model.
