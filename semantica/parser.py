"""Parser for candidate formalizations.

Supported inputs:
  * Lean-style definition files: the expression after ``:=`` is parsed,
    e.g. ``def eligible (age : Nat) : Prop := age > 18``.
  * Plain expression text: ``age ≥ 18 ∨ parent ∨ guardian``.
  * SIR JSON files (handled in cli._load_candidate).

Operators: >= ≤ > < = ≠ == !=, ∧ ∨ ¬, and / or / not, parentheses.
Atoms: ``IDENT OP NUMBER`` comparisons and bare boolean identifiers.
"""
from __future__ import annotations

import re

from .sir import Expr, SIRerror

_TOKEN_RE = re.compile(r"""
    (?P<op>≥|≤|≠|>=|<=|==|!=|>|<|=)
  | (?P<logic>∧|∨|¬|\(|\))
  | (?P<date>\d{4}-\d{2}-\d{2})
  | (?P<num>\d[\d,]*(?:\.\d+)?)
  | (?P<money>\$)
  | (?P<arith>[+\-/])
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<ws>\s+)
""", re.VERBOSE)

# Unit words a model may write after a constant, mapped to
# (canonical unit, scale). Money canonicalizes to cents, so
# "3000 dollars" and "300000 cents" are the same claim, and the
# canonical unit rides on the comparison node: when the variable
# declares a different unit, the kernel reports a unit mismatch
# instead of comparing across units.
_UNIT_SCALE = {
    "dollars": ("cents", 100), "dollar": ("cents", 100),
    "cents": ("cents", 1), "cent": ("cents", 1),
    "days": ("days", 1), "day": ("days", 1),
    "hours": ("hours", 1), "hour": ("hours", 1),
    "years": ("years", 1), "year": ("years", 1),
    "percent": ("percent", 1),
    "mg_per_100ml": ("mg_per_100ml", 1),
}

_KEYWORDS = {"and": "∧", "or": "∨", "not": "¬", "true": "true", "false": "false"}
_OP_NORM = {"≥": ">=", "≤": "<=", "≠": "!=", "=": "=="}
_FLIP_OP = {">": "<", ">=": "<=", "<": ">", "<=": ">=",
            "==": "==", "!=": "!="}


def _tokenize(text: str):
    toks, pos = [], 0
    while pos < len(text):
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise SIRerror(f"cannot tokenize at: {text[pos:pos + 12]!r}")
        pos = m.end()
        if m.lastgroup == "ws":
            continue
        val = m.group()
        if m.lastgroup == "ident" and val.lower() in _KEYWORDS:
            toks.append(("logic", _KEYWORDS[val.lower()]))
        else:
            toks.append((m.lastgroup, val))
    return toks


class _Parser:
    def __init__(self, toks):
        self.toks = toks
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def next(self):
        t = self.peek()
        self.i += 1
        return t

    def parse(self) -> Expr:
        e = self.parse_unless()
        if self.i != len(self.toks):
            raise SIRerror(f"trailing tokens: {self.toks[self.i:]}")
        return e

    def parse_unless(self) -> Expr:
        # Lowest precedence, right-associative: in a chain, the
        # rightmost exception is the outermost and is consulted
        # first, which is how nested statutory exceptions read.
        base = self.parse_or()
        if self.peek() == ("ident", "unless"):
            self.next()
            return Expr.unless_(base, self.parse_unless())
        return base

    def parse_or(self) -> Expr:
        left = self.parse_and()
        while self.peek() == ("logic", "∨"):
            self.next()
            left = Expr.or_(left, self.parse_and())
        return left

    def parse_and(self) -> Expr:
        left = self.parse_not()
        while self.peek() == ("logic", "∧"):
            self.next()
            left = Expr.and_(left, self.parse_not())
        return left

    def parse_not(self) -> Expr:
        if self.peek() == ("logic", "¬"):
            self.next()
            return Expr.not_(self.parse_not())
        return self.parse_atom()

    def _number(self):
        """Parse one numeric operand: integers, decimals (exact
        rationals), fractions (3/2), thousands separators, an
        optional $ prefix, and an optional unit suffix. Returns
        (value, unit): value is an int or a Fraction, unit is the
        canonical unit name or None."""
        from fractions import Fraction
        unit = None
        scale = 1
        if self.peek()[0] == "money":
            self.next()
            unit, scale = "cents", 100
        kind, val = self.next()
        if kind != "num":
            raise SIRerror("expected a number")
        text = val.replace(",", "")
        value = Fraction(text) if "." in text else int(text)
        if self.peek() == ("arith", "/"):
            self.next()
            dkind, dval = self.next()
            if dkind != "num" or "." in dval or "," in dval:
                raise SIRerror("fraction denominator must be an integer")
            value = Fraction(value, int(dval))
        ukind, uval = self.peek()
        if ukind == "ident" and uval in _UNIT_SCALE:
            self.next()
            unit, scale = _UNIT_SCALE[uval]
        if scale != 1:
            value = value * scale
        if isinstance(value, Fraction) and value.denominator == 1:
            value = value.numerator
        return value, unit

    def _operand(self):
        """One side of a comparison: ('const', value, unit) or
        ('var', name, signed_offset) for var, var + k, var - k."""
        kind, val = self.peek()
        if kind == "date":
            self.next()
            return ("const", val, "date")
        if kind == "num" or kind == "money":
            value, unit = self._number()
            return ("const", value, unit)
        if kind != "ident":
            raise SIRerror(f"expected an operand, got {val!r}")
        self.next()
        offset = 0
        akind, aval = self.peek()
        if akind == "arith" and aval in ("+", "-"):
            self.next()
            off, _u = self._number()
            offset = off if aval == "+" else -off
        return ("var", val, offset)

    def parse_atom(self) -> Expr:
        kind, val = self.peek()
        if (kind, val) == ("logic", "("):
            self.next()
            e = self.parse_unless()
            if self.next() != ("logic", ")"):
                raise SIRerror("missing closing parenthesis")
            return e
        if kind == "ident" and val in ("must", "may", "must_not",
                                       "power", "immunity", "exemption"):
            save = self.i
            self.next()
            if self.peek() == ("logic", "("):
                self.next()
                inner = self.parse_unless()
                if self.next() != ("logic", ")"):
                    raise SIRerror("missing closing parenthesis after modality")
                mode = {"must": "obligation", "may": "permission",
                        "must_not": "prohibition", "power": "power",
                        "immunity": "immunity",
                        "exemption": "exemption"}[val]
                return Expr.modal(mode, inner)
            self.i = save
        if (kind, val) == ("logic", "true"):
            self.next()
            return Expr.const(True)
        if (kind, val) == ("logic", "false"):
            self.next()
            return Expr.const(False)
        left = self._operand()
        op_kind, op_val = self.peek()
        if op_kind != "op":
            if left[0] == "var" and left[2] == 0:
                return Expr.var(left[1])
            raise SIRerror("an operand without a comparison is not a "
                           "model expression in the supported fragment")
        self.next()
        op = _OP_NORM.get(op_val, op_val)
        right = self._operand()
        # Normalize to var OP constant. A linear offset on the
        # variable (age + 1 ≥ 19) is shifted onto the constant, and
        # a constant on the left flips the operator (18 ≤ age).
        if left[0] == "var" and right[0] == "const":
            if isinstance(right[1], str):  # a date constant
                if left[2] != 0:
                    raise SIRerror("date constants do not take offsets "
                                   "in the supported fragment")
                return Expr.compare(left[1], op, right[1], unit="date")
            return Expr.compare(left[1], op, right[1] - left[2],
                                unit=right[2])
        if left[0] == "const" and right[0] == "var":
            if isinstance(left[1], str):
                if right[2] != 0:
                    raise SIRerror("date constants do not take offsets "
                                   "in the supported fragment")
                return Expr.compare(right[1], _FLIP_OP[op], left[1],
                                    unit="date")
            return Expr.compare(right[1], _FLIP_OP[op], left[1] - right[2],
                                unit=left[2])
        raise SIRerror("a comparison needs a variable on one side and "
                       "a number on the other in the supported fragment")


def parse_expression(text: str) -> Expr:
    return _Parser(_tokenize(text)).parse()


def parse_model_text(text: str) -> Expr:
    """Parse a candidate model file's text (Lean-style or plain expression)."""
    body = text.strip()
    if ":=" in body:  # Lean-style definition: take the body after :=
        body = body.split(":=", 1)[1].strip()
    # Strip Lean comments line by line: a -- comment on its own line
    # before the expression must not truncate the whole body.
    body = "\n".join(line.split("--")[0] for line in body.splitlines()).strip()
    if not body:
        raise SIRerror("empty model expression")
    return parse_expression(body)
