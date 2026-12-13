#!/usr/bin/env python3
"""Check every statute file under statutes/.

For each <section>.meta.json beside a <section>.lean:

- the meta file carries the required fields (official source URI,
  verbatim English and French text, an attested validity window
  with a read date, and the Lean symbol the file defines);
- when the meta file names a benchmark100 entry, its text and
  source URI match that entry exactly, character for character;
- the Lean file defines the named symbol, contains no `sorry`,
  no `admit`, and no custom `axiom` declaration;
- the Lean file compiles against the built LawLib package, and
  `#print axioms` for the symbol reports no axiom outside
  `propext`, `Classical.choice`, `Quot.sound`. `sorryAx` in the
  report means a `sorry` sits in the dependency chain and fails
  the check.

The check is offline. It reads only this repository.

Usage:
    python tools/check_statutes.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.lean_bridge import ALLOWED_AXIOMS, lean_binary  # noqa: E402

REQUIRED_META = {"benchmark_id", "act", "section", "symbol",
                 "source_uri", "text_en", "text_fr",
                 "validity_window"}


def _lawlib_lib_dir() -> Path:
    return ROOT / "lean" / "LawLib" / ".lake" / "build" / "lib" / "lean"


def ensure_lawlib_built() -> bool:
    lib = _lawlib_lib_dir()
    if (lib / "LawLib.olean").exists():
        return True
    import shutil
    lake = shutil.which("lake")
    if not lake:
        return False
    r = subprocess.run([lake, "build"], cwd=ROOT / "lean" / "LawLib",
                       capture_output=True, text=True, timeout=900)
    return r.returncode == 0 and (lib / "LawLib.olean").exists()


def _lawlib_lean_binary() -> str | None:
    """The lean binary for the toolchain LawLib declares.

    LawLib's oleans are built by that toolchain; a lean from a
    different toolchain reads them as an incompatible header, so
    the statute compile must use the same one.
    """
    toolchain_file = ROOT / "lean" / "LawLib" / "lean-toolchain"
    if toolchain_file.exists():
        name = toolchain_file.read_text(encoding="utf-8").strip()
        version = name.split(":")[-1]
        candidate = (Path.home() / ".elan" / "toolchains" /
                     f"leanprover--lean4---{version}" / "bin" / "lean")
        if candidate.exists():
            return str(candidate)
    return lean_binary()


def check_statutes() -> list[str]:
    problems: list[str] = []
    provisions = {}
    bench = ROOT / "benchmark100" / "provisions100.json"
    if bench.exists():
        provisions = {p["id"]: p for p in json.loads(
            bench.read_text(encoding="utf-8"))["provisions"]}
    binary = _lawlib_lean_binary()
    built = ensure_lawlib_built() if binary else False
    import os
    env = dict(os.environ)
    env["LEAN_PATH"] = str(_lawlib_lib_dir())
    for meta_path in sorted((ROOT / "statutes").rglob("*.meta.json")):
        label = str(meta_path.relative_to(ROOT))
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        missing = REQUIRED_META - set(meta)
        if missing:
            problems.append(f"{label}: missing fields {sorted(missing)}")
            continue
        if not meta["validity_window"].get("read_date"):
            problems.append(f"{label}: validity_window has no read_date")
        lean_path = meta_path.with_suffix("").with_suffix(".lean")
        if not lean_path.exists():
            problems.append(f"{label}: no Lean file at {lean_path.name}")
            continue
        text = lean_path.read_text(encoding="utf-8")
        if re.search(r"\bsorry\b|\badmit\b", text):
            problems.append(f"{label}: Lean file contains sorry/admit")
        if re.search(r"^\s*axiom\s", text, flags=re.MULTILINE):
            problems.append(f"{label}: Lean file declares an axiom")
        if not re.search(rf"^(?:def|abbrev)\s+{re.escape(meta['symbol'])}\b",
                         text, flags=re.MULTILINE):
            problems.append(
                f"{label}: symbol {meta['symbol']} is not defined in "
                f"{lean_path.name}")
        bench_entry = provisions.get(meta["benchmark_id"])
        if bench_entry is not None:
            if meta["text_en"] != bench_entry["text_en"]:
                problems.append(
                    f"{label}: text_en differs from benchmark100 "
                    f"entry {meta['benchmark_id']}")
            if meta["text_fr"] != bench_entry.get("text_fr"):
                problems.append(
                    f"{label}: text_fr differs from benchmark100 "
                    f"entry {meta['benchmark_id']}")
            if meta["source_uri"] != bench_entry["url"]:
                problems.append(
                    f"{label}: source_uri differs from benchmark100 "
                    f"entry {meta['benchmark_id']}")
        if binary and built:
            with tempfile.TemporaryDirectory() as td:
                probe = Path(td) / lean_path.name
                probe.write_text(
                    text + f"\n#print axioms {meta['symbol']}\n",
                    encoding="utf-8")
                r = subprocess.run([binary, str(probe)],
                                   capture_output=True, text=True,
                                   timeout=300, env=env)
                out = r.stdout + r.stderr
                if r.returncode != 0:
                    problems.append(
                        f"{label}: Lean compile failed: "
                        f"{out.strip()[:300]}")
                    continue
                m = re.search(r"depends on axioms: \[([^\]]*)\]", out)
                axioms = ([a.strip() for a in m.group(1).split(",")
                           if a.strip()] if m else [])
                bad = [a for a in axioms if a not in ALLOWED_AXIOMS]
                if bad:
                    problems.append(
                        f"{label}: unapproved axioms {bad}")
        elif binary and not built:
            problems.append(f"{label}: LawLib package did not build")
    return problems


def main() -> int:
    problems = check_statutes()
    for p in problems:
        print("FAIL", p)
    if problems:
        print(f"{len(problems)} statute problem(s)")
        return 1
    count = len(list((ROOT / "statutes").rglob("*.meta.json")))
    print(f"statutes OK: {count} file(s) checked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
