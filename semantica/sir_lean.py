"""Transcription of SIR JSON into the typed Lean SIR.

The typed language lives in lean/SemanticaKernel.lean (TTerm,
SIRP, TEval, evalP). This module turns a SIR JSON expression into
typed Lean data for that language, plus a canonical typed JSON
tree that records every typing decision. A construct the typed
language cannot state raises ValueError, and the caller treats
the translation as unsupported on the Lean path. The typed
language has no division, no modulo, no enum label, and no date
constructors, so those constructs raise here.

Typing rules, stated once for both implementations (this module
and the independent verifier in tools/verify_lean_certificate.py):

- A num leaf is a Nat constant when it is a non-negative integer,
  an Int constant when it is a negative integer, and a Rat
  constant when it is fractional.
- A term variable reads at its declared kind: Nat variables are
  varN, Int variables are varZ.
- Arithmetic promotes its operands to a common type in the order
  Nat, then Int, then Rat. Promotion inserts the explicit
  coercion constructors coeNZ, coeNQ, and coeZQ. Subtraction
  promotes to Int at least, because Python subtraction is signed
  and Nat subtraction saturates. A subtraction stated at Nat
  would change the meaning, so the transcription never produces
  subN.
- A comparison promotes its two sides to a common type and uses
  cmpN, cmpZ, or cmpQ at that type.
- Boolean structure maps directly: and, or, not, modal, unless,
  and decide (a decision list becomes nested branch nodes).
- A string constant, a label, a date, a boolean term variable in
  a term position, and a numeric variable in a proposition
  position all raise.
"""
import re
from fractions import Fraction

_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
_OPS = {">=": "ge", ">": "gt", "<=": "le", "<": "lt", "==": "eq", "!=": "ne"}
_MODES = ("obligation", "permission", "prohibition",
          "power", "immunity", "exemption")
_RANK = {"nat": 0, "int": 1, "rat": 2}


def _name(s):
    if not isinstance(s, str) or not _NAME.match(s):
        raise ValueError(f"simple Lean identifiers required: {s!r}")
    return s


def _string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _fraction(value):
    """A SIR JSON numeric value as a Fraction. Raises on labels,
    dates, and inexact floats."""
    if isinstance(value, bool):
        raise ValueError("boolean is not a numeric constant")
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, dict) and set(value) == {"fraction"}:
        return Fraction(value["fraction"])
    raise ValueError(f"not an exact rational constant: {value!r}")


def _const_term(fr):
    """A numeric constant as a typed term: (text, typed, type)."""
    if fr.denominator == 1:
        n = fr.numerator
        if n >= 0:
            return f"(.constN {n})", {"const": "nat", "value": n}, "nat"
        return f"(.constZ ({n}))", {"const": "int", "value": n}, "int"
    text = f"(.constQ (({fr.numerator}) / {fr.denominator} : Rat))"
    typed = {"const": "rat", "num": fr.numerator, "den": fr.denominator}
    return text, typed, "rat"


def _promote(term, to):
    text, typed, ty = term
    if ty == to:
        return term
    ctor = {("nat", "int"): "coeNZ", ("nat", "rat"): "coeNQ",
            ("int", "rat"): "coeZQ"}[(ty, to)]
    return f"(.{ctor} {text})", {"coe": [ty, to], "arg": typed}, to


def _term(node, kinds):
    """A SIR JSON term as a typed term: (text, typed, type)."""
    kind = node["kind"]
    if kind == "num":
        return _const_term(_fraction(node["value"]))
    if kind == "var":
        name = _name(node["var"])
        ty = kinds.get(name)
        if ty == "nat":
            return f"(.varN {_string(name)})", {"var": "nat", "name": name}, "nat"
        if ty == "int":
            return f"(.varZ {_string(name)})", {"var": "int", "name": name}, "int"
        raise ValueError(f"term variable {name} has no numeric kind")
    if kind == "arith":
        op = node["value"]
        if op not in ("add", "sub", "mul", "min", "max"):
            raise ValueError(f"arithmetic operation outside the typed "
                             f"language: {op}")
        args = node["args"]
        if op == "sub" and len(args) != 2:
            raise ValueError("subtraction takes exactly two operands")
        if len(args) < 1:
            raise ValueError("arithmetic with no operands")
        terms = [_term(a, kinds) for a in args]
        rank = max(_RANK[t[2]] for t in terms)
        if op == "sub":
            rank = max(rank, _RANK["int"])
        to = ("nat", "int", "rat")[rank]
        terms = [_promote(t, to) for t in terms]
        ctor = op + {"nat": "N", "int": "Z", "rat": "Q"}[to]
        text, typed = terms[0][0], terms[0][1]
        for other in terms[1:]:
            text = f"(.{ctor} {text} {other[0]})"
            typed = {op: to, "args": [typed, other[1]]}
        return text, typed, to
    raise ValueError(f"not an arithmetic term: {kind}")


def _compare(op, lhs, rhs):
    if op not in _OPS:
        raise ValueError(f"comparison operator outside the typed language: {op}")
    to = ("nat", "int", "rat")[max(_RANK[lhs[2]], _RANK[rhs[2]])]
    lhs = _promote(lhs, to)
    rhs = _promote(rhs, to)
    ctor = {"nat": "cmpN", "int": "cmpZ", "rat": "cmpQ"}[to]
    text = f"(.{ctor} .{_OPS[op]} {lhs[0]} {rhs[0]})"
    typed = {"cmp": to, "op": op, "lhs": lhs[1], "rhs": rhs[1]}
    return text, typed


def transcribe(node, kinds):
    """A SIR JSON proposition as typed Lean data.

    Returns (lean_text, typed_json). `kinds` maps variable names
    to their Lean kinds: "nat", "int", or "bool". Raises
    ValueError on any construct the typed language cannot state.
    """
    kind = node["kind"]
    if kind == "compare":
        if node.get("args"):
            lhs = _term(node["args"][0], kinds)
            rhs = _term(node["args"][1], kinds)
            return _compare(node["op"], lhs, rhs)
        value = node["value"]
        if isinstance(value, str):
            raise ValueError("string comparisons are outside the typed "
                             "language (enum labels and dates)")
        name = _name(node["var"])
        ty = kinds.get(name)
        if ty not in ("nat", "int"):
            raise ValueError(f"compared variable {name} has no numeric kind")
        var = _term({"kind": "var", "var": name}, kinds)
        return _compare(node["op"], var, _const_term(_fraction(value)))
    if kind == "var":
        name = _name(node["var"])
        if kinds.get(name) != "bool":
            raise ValueError(f"proposition variable {name} is not boolean")
        return f"(.bvar {_string(name)})", {"bvar": name}
    if kind == "const":
        if not isinstance(node["value"], bool):
            raise ValueError("a const proposition holds a boolean")
        return (f"(.const {str(node['value']).lower()})",
                {"const": node["value"]})
    if kind in ("and", "or"):
        args = node["args"]
        if not args:
            val = kind == "and"
            return (f"(.const {str(val).lower()})", {"const": val})
        text, typed = transcribe(args[0], kinds)
        for a in args[1:]:
            t2, ty2 = transcribe(a, kinds)
            text = f"(.{kind} {text} {t2})"
            typed = {kind: [typed, ty2]}
        return text, typed
    if kind == "not":
        text, typed = transcribe(node["args"][0], kinds)
        return f"(.not {text})", {"not": typed}
    if kind == "modal":
        if node["value"] not in _MODES:
            raise ValueError(f"modality outside the typed language: "
                             f"{node['value']}")
        text, typed = transcribe(node["args"][0], kinds)
        return (f"(.modal .{node['value']} {text})",
                {"modal": {"mode": node["value"], "inner": typed}})
    if kind == "unless":
        base, bty = transcribe(node["args"][0], kinds)
        exc, ety = transcribe(node["args"][1], kinds)
        return f"(.unless {base} {exc})", {"unless": [bty, ety]}
    if kind == "decide":
        args = node["args"]
        if len(args) % 2 != 1:
            raise ValueError("a decision list has guard/outcome pairs "
                             "and a default")
        text, typed = transcribe(args[-1], kinds)
        for i in range(len(args) - 3, -1, -2):
            g, gty = transcribe(args[i], kinds)
            o, oty = transcribe(args[i + 1], kinds)
            text = f"(.branch {g} {o} {text})"
            typed = {"branch": [gty, oty, typed]}
        return text, typed
    raise ValueError(f"construct outside the typed language: {kind}")


def world_text(params):
    """The typed world built from one declaration's parameters.
    Each parameter value feeds every slot its type can read, so a
    name reads the same value at Nat, Int, and Rat."""
    slots = {"nat": [], "int": [], "rat": [], "bool": []}
    for p in params:
        name = _name(p["name"])
        if p["kind"] == "nat":
            slots["nat"].append((name, name))
            slots["int"].append((name, f"({name} : Int)"))
            slots["rat"].append((name, f"({name} : Rat)"))
        elif p["kind"] == "int":
            slots["int"].append((name, name))
            slots["rat"].append((name, f"({name} : Rat)"))
        elif p["kind"] == "bool":
            slots["bool"].append((name, name))
        else:
            raise ValueError(f"parameter kind outside the typed language: "
                             f"{p['kind']}")
    fns = []
    for slot in ("nat", "int", "rat", "bool"):
        zero = "false" if slot == "bool" else "0"
        entries = slots[slot]
        if not entries:
            fns.append(f"fun _ => {zero}")
            continue
        body = zero
        for name, val in reversed(entries):
            body = f"if s = {_string(name)} then {val} else {body}"
        fns.append(f"fun s => {body}")
    return "⟨" + ", ".join(fns) + "⟩"


def proof_text_typed(symbol, params, candidate, reference=None, helpers=()):
    """A Lean proof script for the typed path (lean-condition/2).

    The script states, for every parameter assignment, that the
    declaration holds exactly when evalP of the transcribed typed
    SIR holds in the world built from that assignment. For a
    VERIFIED result it states the same for the grounded reference.
    """
    _name(symbol)
    kinds = {}
    for p in params:
        name = _name(p["name"])
        if name in kinds:
            raise ValueError("duplicate parameter")
        if p["kind"] not in ("nat", "int", "bool"):
            raise ValueError(f"parameter kind outside the typed language: "
                             f"{p['kind']}")
        kinds[name] = p["kind"]
    names = {"nat": "Nat", "int": "Int", "bool": "Bool"}
    binders = " ".join(f"({p['name']} : {names[p['kind']]})" for p in params)
    app = f"_root_.{_name(symbol)} " + " ".join(
        f"({p['name']} := {p['name']})" for p in params)
    signature = " → ".join([names[p["kind"]] for p in params] + ["Prop"])
    world = world_text(params)
    unfold = ", ".join("_root_." + _name(n) for n in helpers)
    simp_only = ("simp only [Semantica.evalP, Semantica.TEval, "
                 "Semantica.CmpOp.applyN, Semantica.CmpOp.applyZ, "
                 "Semantica.CmpOp.apply]")
    chain = " <;> ".join([f"cases {p['name']}" for p in params
                          if p["kind"] == "bool"] + [simp_only])
    script = ("import Subject\nimport SemanticaKernel\n\n"
              f"example : {signature} := @_root_.{symbol}\n")
    for theorem, expr in (("translationChecked", candidate),
                          ("conditionChecked", reference)):
        if expr is None:
            continue
        data, _typed = transcribe(expr.to_json(), kinds)
        script += (
            f"\ntheorem {theorem} {binders} : ({app}) ↔ "
            f"(Semantica.evalP {data} {world} = true) := by\n"
            f"  unfold _root_.{symbol}\n"
            f"  {chain} <;>\n"
            f"    first\n"
            f"      | rfl\n"
            f"      | omega\n"
            f"      | (simp [{unfold}] <;> omega)\n"
            f"      | (simp [{unfold}])\n"
            f"\n#print axioms {theorem}\n")
    return script
