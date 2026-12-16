"""Generate a bounded conformance matrix from independent Python oracles."""
from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
LIB = HERE.parents[1] / "lean/LawLib"


def bit(x):
    return str(bool(x)).lower()


def event(x, y):
    return f"(fun i => if i == 0 then {bit(x)} else {bit(y)})"


def cases():
    bits = (False, True)
    for aa, ab, ba, bb in product(bits, repeat=4):
        edges = ((aa, ab), (ba, bb))
        frame = f"⟨[0,1],fun w => if w == 0 then {event(aa,ab)} else {event(ba,bb)}⟩"
        r = {(i,j) for i,j in product(range(2), repeat=2) if edges[i][j]}
        serial = all(any(row) for row in edges)
        refl = aa and bb
        trans = all((a,d) in r for a,b in r for c,d in r if b == c)
        eucl = all((b,d) in r for a,b in r for c,d in r if a == c)
        systems = {"K": True, "T": refl, "S4": refl and trans,
                   "S5": refl and trans and eucl, "KD45": serial and trans and eucl}
        for system, ok in systems.items():
            yield "Modal", f"Modal.accepts .{system} {frame}", bit(ok)
        for p in product(bits, repeat=2):
            box = all(p[j] for i,j in r if i == 0)
            yield "Deontic.KD", f"Deontic.KD.check ⟨{frame},0,{event(*p)}⟩", bit(serial and box)
            model = f"⟨[0,1],[0],fun _ => ({frame} : Frame).edge⟩"
            for belief in bits:
                ok = systems["KD45" if belief else "S5"]
                yield "Epistemic", f"Epistemic.check ⟨{model},0,0,{event(*p)},{bit(belief)}⟩", bit(ok and box)

    for a,b,c,d,x,y in product(bits, repeat=6):
        ranks = [int(a), int(b)]
        candidates = [i for i,v in enumerate([c,d]) if v]
        query = f"⟨[0,1],fun i => if i == 0 then {int(a)} else {int(b)}, {event(c,d)}, {event(x,y)}⟩"
        expected = "none"
        if candidates:
            best = min(ranks[i] for i in candidates)
            expected = "some " + bit(all([x,y][i] for i in candidates if ranks[i] == best))
        for ns in ("Deontic.Best", "Counterfactual.Closest"):
            yield ns, f"{ns}.check {query}", expected

    for e, m, edge in product(bits, repeat=3):
        edges = "[(2,1),(3,2)]" if edge else "[(2,1)]"
        result = "supported" if not e or (m and edge) else "conflict" if m else "opposed"
        q = f"(Composition.report {bit(e)} {bit(m)} {edges})"
        yield "Defeasible", f"Defeasible.resolve {q}", "." + result
        yield "Defeasible", f"Defeasible.resolve {{ {q} with rules := {q}.rules.reverse }}", "." + result

    for stop, now, filed, survives in product([2,4],range(5),[None,0,1,2,3,4],bits):
        f = "none" if filed is None else f"some {filed}"
        q = f"⟨0,{stop},{now},2,{f},{bit(survives)}⟩"
        breach = now > 2 and (stop > 2 or survives) and (filed is None or filed > 2)
        yield "Temporal", f"Temporal.check {q}", bit(breach)
        yield "Temporal", f"(Temporal.phase {q} == .breached)", bit(breach)

    for initial, low, high in product(bits, repeat=3):
        eq = f"(fun i prev => if h : 0 < i then (if prev ⟨0,h⟩ then {bit(high)} else {bit(low)}) else {bit(initial)})"
        q = f"⟨2,{eq},0,1⟩"
        yield "Causal", f"Causal.check {q}", bit(low != high)
        for setting, expected in product(bits, repeat=2):
            yield "Counterfactual.Structural", f"Counterfactual.Structural.check ⟨{q},{bit(setting)},{bit(expected)}⟩", bit([low,high][setting] == expected)

    for left, right, bottom, top in product(range(3), repeat=4):
        inner = f"⟨1,1,⟨{left},{bottom}⟩,⟨{right},{top}⟩⟩"
        q = f"⟨⟨1,1,⟨0,0⟩,⟨1,2⟩⟩,{inner}⟩"
        subset = left < right and bottom < top and all(x <= 1 for x in range(left,right+1))
        yield "Spatial", f"Spatial.check {q}", bit(subset)

    for x,y,n in product(range(3), repeat=3):
        q = f"⟨⟨[(0,{x}),(1,{y})],{x+y}⟩,(· == 0),{n},2⟩"
        yield "Probabilistic", f"Probabilistic.check {q}", bit(x+y > 0 and Fraction(x,x+y) >= Fraction(n,2))


def main():
    if not __debug__:
        raise SystemExit("Oracle checks require Python assertions")
    start = time.monotonic()
    subprocess.run(["lake","build","LawLib.Reasoning"], cwd=LIB, check=True)
    profiles = json.loads((HERE / "profiles.json").read_text())
    counts = Counter()
    lines = ["import LawLib.Reasoning", "open LawLib"]
    for family, expr, answer in cases():
        counts[family] += 1
        lines.append(f"example : {expr} = {answer} := by decide +kernel")
    assert set(counts) == {p["namespace"] for p in profiles}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Oracle.lean"
        path.write_text("\n".join(lines) + "\n")
        subprocess.run(["lake","env","lean",str(path)],cwd=LIB,check=True)
        path.write_text("\n".join(lines[:2]) + "\nexample : Modal.accepts .K ⟨[0], fun _ _ => false⟩ = false := by decide\n")
        mutant = subprocess.run(["lake","env","lean",str(path)],cwd=LIB,capture_output=True,text=True)
        assert mutant.returncode and "decide" in mutant.stdout, mutant
    print(json.dumps(dict(cases=counts,total=sum(counts.values()),seconds=round(time.monotonic()-start,2))))
    return counts


if __name__ == "__main__":
    main()
