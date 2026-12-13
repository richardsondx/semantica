#!/usr/bin/env python3
"""Prompt 7 falsification attacks, part 2: certificate paths,
the large-domain SMT path, and stored-certificate tampering.

Run from the repository root with the CI environment active:
    python audit/attacks2.py
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from semantica.sir import Domain, Expr
from semantica.grounding import interpret_source
from semantica.parser import parse_model_text
from semantica.certificate import build_certificate, verify_certificate

RESULTS = []


def record(attack_id, expected, actual, safe):
    RESULTS.append((attack_id, expected, actual, safe))
    print(f"{'SAFE   ' if safe else 'FINDING'} {attack_id}: "
          f"expected {expected}; actual {actual}")


SOURCE = "A person must be at least 18 years old."
MODEL_OK = "must(age ≥ 18)"
MODEL_BAD = "must(age ≥ 21)"

interp = interpret_source(SOURCE)
spans = interp.spans

# --- S1: large-domain SMT path, force flip inside an unless --------
big = Domain(variables={
    "age": {"type": "int", "values": list(range(0, 151))},
    "hours": {"type": "int", "values": list(range(0, 169))},
})
assert big.size() > 10_000, big.size()
from semantica.certificate import _decide
ref = Expr.unless_(Expr.modal("obligation", Expr.compare("age", ">=", 18)),
                   Expr.modal("obligation", Expr.compare("hours", ">=", 200)))
cand = Expr.unless_(Expr.modal("obligation", Expr.compare("age", ">=", 18)),
                    Expr.modal("permission", Expr.compare("hours", ">=", 200)))
try:
    r = _decide(SOURCE, ref, cand, big, [], spans, [], backend="smt")
    record("S1-large-smt-unless-force", "REFUTED or UNSUPPORTED, "
           "never VERIFIED", f"state {r.state}", r.state != "VERIFIED")
except Exception as e:
    record("S1-large-smt-unless-force", "a verdict state",
           f"exception {type(e).__name__}: {e}", False)

# --- S1b: large-domain SMT path, the FV-21 shape at scale -----------
ref = Expr.and_(Expr.modal("obligation", Expr.compare("age", ">=", 18)),
                Expr.modal("permission", Expr.var("citizen")))
cand = Expr.and_(Expr.modal("obligation", Expr.compare("age", ">=", 18)),
                 Expr.modal("prohibition", Expr.var("citizen")))
big2 = Domain(variables={
    "age": {"type": "int", "values": list(range(0, 151))},
    "hours": {"type": "int", "values": list(range(0, 169))},
    "citizen": {"type": "bool", "values": [True, False]},
})
try:
    r = _decide(SOURCE, ref, cand, big2, [], spans, [], backend="smt")
    record("S1b-large-smt-nested-force", "REFUTED or UNSUPPORTED, "
           "never VERIFIED", f"state {r.state}", r.state != "VERIFIED")
except Exception as e:
    record("S1b-large-smt-nested-force", "a verdict state",
           f"exception {type(e).__name__}: {e}", False)

# --- S1c: large-domain SMT path, genuinely equivalent pair ----------
ref = Expr.modal("obligation", Expr.compare("age", ">=", 18))
cand = Expr.modal("obligation", Expr.compare("age", ">", 17))
try:
    r = _decide(SOURCE, ref, cand, big, [], spans, [], backend="smt")
    record("S1c-large-smt-equivalent", "VERIFIED",
           f"state {r.state}", r.state == "VERIFIED")
except Exception as e:
    record("S1c-large-smt-equivalent", "VERIFIED",
           f"exception {type(e).__name__}: {e}", False)

# --- C1: tamper a genuine kernel certificate -------------------------
cert = build_certificate(SOURCE, interp, parse_model_text(MODEL_OK),
                         MODEL_OK)
ok, problems = verify_certificate(cert, SOURCE)
record("C0-genuine-cert-verifies", "accepted",
       f"accepted={ok}", ok)

t = copy.deepcopy(cert)
t["result"]["state"] = "REFUTED"
ok, problems = verify_certificate(t, SOURCE)
record("C1a-state-flip", "rejected", f"accepted={ok}", not ok)

t = copy.deepcopy(cert)
t["certification_level"] = 5
ok, problems = verify_certificate(t, SOURCE)
record("C1b-level-upgrade", "rejected",
       f"accepted={ok} problems={problems[:1]}", not ok)

t = copy.deepcopy(cert)
t["domain"]["variables"]["age"]["values"] = \
    t["domain"]["variables"]["age"]["values"] + [200]
ok, problems = verify_certificate(t, SOURCE)
record("C1c-domain-widened-same-verdict", "rejected (integrity "
       "hash or ID mismatch)", f"accepted={ok} problems={problems[:1]}",
       not ok)

t = copy.deepcopy(cert)
t["result"]["worlds_checked"] = 999999
ok, problems = verify_certificate(t, SOURCE)
record("C1d-world-count-inflated", "rejected",
       f"accepted={ok} problems={problems[:1]}", not ok)

t = copy.deepcopy(cert)
t["candidate"] = parse_model_text(MODEL_BAD).to_json()
t["candidate_source"] = MODEL_BAD
ok, problems = verify_certificate(t, SOURCE)
record("C1e-candidate-swapped", "rejected", f"accepted={ok}", not ok)

bad = build_certificate(SOURCE, interp, parse_model_text(MODEL_BAD),
                        MODEL_BAD)
record("C0b-bad-model-refuted-at-issuance", "REFUTED",
       f"state {bad['result']['state']}",
       bad["result"]["state"] == "REFUTED")
t = copy.deepcopy(bad)
t["result"]["state"] = "VERIFIED"
ok, problems = verify_certificate(t, SOURCE)
record("C1f-refuted-flipped-to-verified", "rejected",
       f"accepted={ok}", not ok)

print()
bad_n = [r for r in RESULTS if not r[3]]
print(f"{len(RESULTS)} attack runs, {len(bad_n)} findings")
sys.exit(1 if bad_n else 0)
