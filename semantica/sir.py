"""Semantic Intermediate Representation (SIR).

A SIR expression is a boolean function over a *world*: a finite assignment
of values to declared variables. Two representations are semantically
equivalent, relative to a declared finite domain and declared assumptions,
when they agree on every admissible world in that domain.

SIR is deliberately small. The kernel only certifies claims inside the
supported fragment documented in README.md and docs/SCOPE.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Iterator


class SIRerror(ValueError):
    pass


@dataclass(frozen=True)
class Expr:
    kind: str  # compare | var | and | or | not | const
    args: tuple = ()
    var: str = ""
    op: str = ""
    value: Any = None
    # For compare nodes: the unit the constant was written in,
    # canonicalized at parse time (dollars become cents). None
    # means the constant is read in the variable's declared unit.
    unit: str | None = None

    # -- constructors -----------------------------------------------------
    @staticmethod
    def compare(var: str, op: str, value: Any, unit: str | None = None) -> "Expr":
        return Expr("compare", var=var, op=op, value=value, unit=unit)

    @staticmethod
    def var(name: str) -> "Expr":
        return Expr("var", var=name)

    @staticmethod
    def const(b: bool) -> "Expr":
        return Expr("const", value=bool(b))

    @staticmethod
    def and_(*xs: "Expr") -> "Expr":
        return Expr("and", args=tuple(xs))

    @staticmethod
    def or_(*xs: "Expr") -> "Expr":
        return Expr("or", args=tuple(xs))

    @staticmethod
    def not_(x: "Expr") -> "Expr":
        return Expr("not", args=(x,))

    @staticmethod
    def modal(mode: str, inner: "Expr") -> "Expr":
        """Deontic and Hohfeldian modality: obligation, permission,
        prohibition (deontic), and power, immunity, exemption
        (Hohfeldian positions), carried as structure, never
        collapsed into the propositional content. must(p), may(p),
        must_not(p), power(p), immunity(p), exemption(p). Force is
        compared structurally: a power is not an obligation, and a
        model that swaps one for the other is refuted on force."""
        if mode not in ("obligation", "permission", "prohibition",
                        "power", "immunity", "exemption"):
            raise SIRerror(f"unknown modality: {mode}")
        return Expr("modal", args=(inner,), value=mode)

    @staticmethod
    def unless_(base: "Expr", exception: "Expr") -> "Expr":
        """Defeasible rule: base holds unless the exception does.
        When the exception holds, the rule imposes nothing (True).
        Nesting gives priority: in (R unless E1) unless E2, the
        outer exception is consulted first."""
        return Expr("unless", args=(base, exception))

    @staticmethod
    def decide(pairs: list, default: "Expr") -> "Expr":
        """A prioritized decision list: (guard, outcome) pairs in
        priority order, plus a default outcome. The first guard that
        holds decides the outcome; later rules never fire. Unlike
        unless, an outcome may invert the default (an exception that
        grants what the general rule denies), and order matters:
        swapping two pairs is a different rule system, which the
        kernel detects. This is the prioritized-default form; the
        boolean suspension form is unless."""
        flat = []
        for guard, outcome in pairs:
            flat += [guard, outcome]
        flat.append(default)
        return Expr("decide", args=tuple(flat))

    # -- semantics --------------------------------------------------------
    def evaluate(self, world: dict) -> bool:
        if self.kind == "const":
            return bool(self.value)
        if self.kind == "var":
            if self.var not in world:
                raise SIRerror(f"unbound variable: {self.var}")
            return bool(world[self.var])
        if self.kind == "compare":
            if self.var not in world:
                raise SIRerror(f"unbound variable: {self.var}")
            lhs = world[self.var]
            rhs = self.value
            return {
                ">": lhs > rhs, ">=": lhs >= rhs, "<": lhs < rhs,
                "<=": lhs <= rhs, "==": lhs == rhs, "!=": lhs != rhs,
            }[self.op]
        if self.kind == "and":
            return all(a.evaluate(world) for a in self.args)
        if self.kind == "or":
            return any(a.evaluate(world) for a in self.args)
        if self.kind == "not":
            return not self.args[0].evaluate(world)
        if self.kind == "modal":
            # Propositional content. The deontic force is compared
            # structurally by the kernel, never by evaluation.
            return self.args[0].evaluate(world)
        if self.kind == "unless":
            base, exception = self.args
            return True if exception.evaluate(world) else base.evaluate(world)
        if self.kind == "decide":
            args = self.args
            for i in range(0, len(args) - 1, 2):
                if args[i].evaluate(world):
                    return args[i + 1].evaluate(world)
            return args[-1].evaluate(world)
        raise SIRerror(f"unknown expr kind: {self.kind}")

    def variables(self) -> set:
        out = set()
        if self.kind in ("compare", "var"):
            out.add(self.var)
        for a in self.args:
            out |= a.variables()
        return out

    def walk(self) -> Iterator["Expr"]:
        yield self
        for a in self.args:
            yield from a.walk()

    # -- serialization ----------------------------------------------------
    def to_json(self) -> dict:
        d: dict = {"kind": self.kind}
        if self.kind in ("compare", "var"):
            d["var"] = self.var
        if self.kind == "compare":
            d["op"] = self.op
            if self.unit is not None:
                d["unit"] = self.unit
            v = self.value
            if isinstance(v, Fraction):
                # Integral rationals serialize as plain integers, so
                # existing certificates and models are unchanged.
                d["value"] = v.numerator if v.denominator == 1 else \
                    {"fraction": f"{v.numerator}/{v.denominator}"}
            else:
                d["value"] = v
        if self.kind in ("const", "modal"):
            d["value"] = self.value
        if self.args:
            d["args"] = [a.to_json() for a in self.args]
        return d

    @staticmethod
    def from_json(d: dict) -> "Expr":
        kind = d["kind"]
        args = tuple(Expr.from_json(a) for a in d.get("args", []))
        value = d.get("value")
        if isinstance(value, dict) and "fraction" in value:
            value = Fraction(value["fraction"])
        return Expr(kind, args=args, var=d.get("var", ""), op=d.get("op", ""),
                    value=value, unit=d.get("unit"))

    def __str__(self) -> str:
        if self.kind == "compare":
            sym = {">=": "≥", "<=": "≤", "!=": "≠", "==": "="}.get(self.op, self.op)
            unit = f" {self.unit}" if self.unit else ""
            return f"{self.var} {sym} {self.value}{unit}"
        if self.kind == "var":
            return self.var
        if self.kind == "const":
            return "true" if self.value else "false"
        if self.kind == "not":
            return f"¬({self.args[0]})"
        if self.kind == "modal":
            word = {"obligation": "must", "permission": "may",
                    "prohibition": "must_not", "power": "power",
                    "immunity": "immunity", "exemption": "exemption"}[self.value]
            return f"{word}({self.args[0]})"
        if self.kind == "unless":
            return f"({self.args[0]} unless {self.args[1]})"
        if self.kind == "decide":
            parts = [f"{self.args[i]} => {self.args[i + 1]}"
                     for i in range(0, len(self.args) - 1, 2)]
            parts.append(f"else => {self.args[-1]}")
            return "decide(" + ", ".join(parts) + ")"
        joiner = " ∧ " if self.kind == "and" else " ∨ "
        return "(" + joiner.join(str(a) for a in self.args) + ")"


@dataclass
class Domain:
    """Declared finite domain: variable -> list of possible values."""
    variables: dict = field(default_factory=dict)  # name -> {"type":..., "values":[...]}

    def size(self) -> int:
        """Number of worlds in the domain (product of value counts)."""
        n = 1
        for spec in self.variables.values():
            n *= len(spec["values"])
        return n

    def worlds(self) -> Iterator[dict]:
        names = list(self.variables.keys())
        value_lists = [self.variables[n]["values"] for n in names]
        if not names:
            yield {}
            return
        idx = [0] * len(names)
        while True:
            yield {n: value_lists[i][idx[i]] for i, n in enumerate(names)}
            p = len(names) - 1
            while p >= 0:
                idx[p] += 1
                if idx[p] < len(value_lists[p]):
                    break
                idx[p] = 0
                p -= 1
            if p < 0:
                return

    def size(self) -> int:
        n = 1
        for v in self.variables.values():
            n *= len(v["values"])
        return n

    def to_json(self) -> dict:
        return {"variables": self.variables}

    @staticmethod
    def from_json(d: dict) -> "Domain":
        return Domain(variables=d["variables"])


def int_domain(var: str, lo: int, hi: int, unit: str | None = None) -> Domain:
    spec: dict = {"type": "int", "values": list(range(lo, hi + 1))}
    if unit is not None:
        spec["unit"] = unit
    return Domain(variables={var: spec})


def date_domain(var: str, first: str, last: str) -> Domain:
    """A calendar-date variable over an inclusive ISO range. World
    values are ISO date strings; ISO dates order lexicographically
    exactly as they order chronologically, so the kernel's
    comparisons need no conversion."""
    import datetime as _dt
    d0 = _dt.date.fromisoformat(first)
    d1 = _dt.date.fromisoformat(last)
    if d1 < d0:
        raise SIRerror("date domain end precedes its start")
    if (d1 - d0).days > 4000:
        raise SIRerror("date domain spans more than 4000 days")
    values = [(d0 + _dt.timedelta(days=i)).isoformat()
              for i in range((d1 - d0).days + 1)]
    return Domain(variables={var: {"type": "date", "values": values,
                                   "unit": "date"}})


def merge_domains(*domains: Domain) -> Domain:
    out: dict = {}
    for d in domains:
        for k, v in d.variables.items():
            if k in out and out[k] != v:
                raise SIRerror(f"conflicting domain for variable: {k}")
            out[k] = v
    return Domain(variables=out)
