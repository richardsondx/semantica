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
  | (?P<num>\d[\d,]*\d(?:\.\d+)?|\d(?:\.\d+)?)
  | (?P<money>\$)
  | (?P<arith>[+\-*/])
  | (?P<comma>,)
  | (?P<label>\#[A-Za-z_][A-Za-z0-9_]*)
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

    # -- arithmetic terms ---------------------------------------------
    # A term is built from variables and exact rational constants
    # with +, -, * and division by a constant, plus min/max over
    # two terms. Terms appear inside generalized comparisons.
    def _factor(self):
        """One factor: (term_expr, unit). The unit is set only when
        the factor is a bare number with a unit suffix, so the
        legacy var OP constant normalization can keep it."""
        from fractions import Fraction
        kind, val = self.peek()
        if (kind, val) == ("logic", "("):
            self.next()
            t, _u = self._term()
            if self.next() != ("logic", ")"):
                raise SIRerror("missing closing parenthesis in term")
            return t, None
        if (kind, val) == ("arith", "-"):
            self.next()
            t, _u = self._factor()
            if t.kind == "num":
                return Expr.num(-t.value), None
            return Expr.arith("mul", Expr.num(-1), t), None
        if kind == "label":
            self.next()
            return Expr.label(val[1:]), None
        if kind == "date":
            raise SIRerror("dates are not arithmetic terms")
        if kind == "num" or kind == "money":
            value, unit = self._number()
            if unit == "percent":
                # Inside a term, "55 percent" is the exact
                # rational 55/100.
                return Expr.num(Fraction(value, 100)), None
            return Expr.num(value), unit
        if kind == "ident":
            self.next()
            if val in ("min", "max") and self.peek() == ("logic", "("):
                self.next()
                a, _ = self._term()
                if self.next()[0] != "comma":
                    raise SIRerror("min/max take two terms")
                b, _ = self._term()
                if self.next() != ("logic", ")"):
                    raise SIRerror("missing closing parenthesis in min/max")
                return Expr.arith(val, a, b), None
            return Expr.var(val), None
        raise SIRerror(f"expected a term, got {val!r}")

    def _product(self):
        left, unit = self._factor()
        while self.peek()[0] == "arith" and self.peek()[1] in ("*", "/"):
            _k, sym = self.next()
            right, _u = self._factor()
            if sym == "*":
                left = Expr.arith("mul", left, right)
            else:
                if right.kind != "num" or right.value == 0:
                    raise SIRerror(
                        "division in a term is by a nonzero constant "
                        "only in the supported fragment")
                from fractions import Fraction
                left = Expr.arith(
                    "mul", left, Expr.num(Fraction(1, 1) / right.value))
            unit = None
        return left, unit

    def _term(self):
        left, unit = self._product()
        while self.peek()[0] == "arith" and self.peek()[1] in ("+", "-"):
            _k, sym = self.next()
            right, _u = self._product()
            left = Expr.arith("add" if sym == "+" else "sub",
                              left, right)
            unit = None
        return left, unit

    def _build_compare(self, left, left_unit, op, right, right_unit):
        """Assemble a comparison from two terms, keeping the
        legacy var OP constant normalization (offset shifts,
        flipped constants, date constants, unit carriage) for
        the shapes that had it, and the generalized term form
        for everything else."""
        from fractions import Fraction

        def _plain(v):
            # Integral rationals ride as plain ints, exactly as
            # the number parser has always normalized them; the
            # SMT and proof backends branch on the distinction.
            if isinstance(v, Fraction) and v.denominator == 1:
                return v.numerator
            return v

        # var OP enum label (equality only)
        if left.kind == "var" and right.kind == "label":
            if op not in ("==", "!="):
                raise SIRerror("enum labels compare by equality only")
            return Expr.compare(left.var, op, right.value)
        if left.kind == "label" and right.kind == "var":
            if op not in ("==", "!="):
                raise SIRerror("enum labels compare by equality only")
            return Expr.compare(right.var, op, left.value)
        # var OP constant
        if left.kind == "var" and right.kind == "num":
            return Expr.compare(left.var, op, _plain(right.value),
                                unit=right_unit)
        # constant OP var (flip)
        if left.kind == "num" and right.kind == "var":
            return Expr.compare(right.var, _FLIP_OP[op],
                                _plain(left.value), unit=left_unit)
        # (var + k) OP constant and (var - k) OP constant: the
        # linear offset shifts onto the constant, as before.
        if left.kind == "arith" and left.value in ("add", "sub") \
                and right.kind == "num":
            a, b = left.args
            if a.kind == "var" and b.kind == "num":
                offset = b.value if left.value == "add" else -b.value
                return Expr.compare(a.var, op,
                                    _plain(right.value - offset),
                                    unit=right_unit)
        # constant OP (var + k): flip and shift, as before.
        if left.kind == "num" and right.kind == "arith" \
                and right.value in ("add", "sub"):
            a, b = right.args
            if a.kind == "var" and b.kind == "num":
                offset = b.value if right.value == "add" else -b.value
                return Expr.compare(a.var, _FLIP_OP[op],
                                    _plain(left.value - offset),
                                    unit=left_unit)
        return Expr.compare_terms(left, op, right)

    def parse_atom(self) -> Expr:
        kind, val = self.peek()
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
        if kind == "date":
            # A date constant on the left of a comparison.
            self.next()
            op_kind, op_val = self.peek()
            if op_kind != "op":
                raise SIRerror("a date constant needs a comparison")
            self.next()
            op = _OP_NORM.get(op_val, op_val)
            right, _u = self._term()
            if right.kind != "var":
                raise SIRerror("a date comparison needs a variable "
                               "on the other side")
            return Expr.compare(right.var, _FLIP_OP[op], val,
                                unit="date")
        # Term attempt, with rewind to the boolean parenthesis
        # path when the text is not a term or a comparison.
        save = self.i
        try:
            left, left_unit = self._term()
        except SIRerror:
            self.i = save
            if (kind, val) == ("logic", "("):
                self.next()
                e = self.parse_unless()
                if self.next() != ("logic", ")"):
                    raise SIRerror("missing closing parenthesis")
                return e
            raise
        op_kind, op_val = self.peek()
        if op_kind != "op":
            if left.kind == "var":
                return Expr.var(left.var)
            self.i = save
            if (kind, val) == ("logic", "("):
                self.next()
                e = self.parse_unless()
                if self.next() != ("logic", ")"):
                    raise SIRerror("missing closing parenthesis")
                return e
            raise SIRerror("an operand without a comparison is not a "
                           "model expression in the supported fragment")
        self.next()
        op = _OP_NORM.get(op_val, op_val)
        if self.peek()[0] == "date":
            _dk, dval = self.next()
            if left.kind != "var":
                raise SIRerror("a date comparison needs a variable "
                               "on the other side")
            return Expr.compare(left.var, op, dval, unit="date")
        right, right_unit = self._term()
        return self._build_compare(left, left_unit, op, right,
                                   right_unit)


def parse_expression(text: str) -> Expr:
    return _Parser(_tokenize(text)).parse()


def parse_model_text(text: str) -> Expr:
    """Parse a candidate model file's text (Lean-style or plain expression)."""
    body = text.strip()
    if ":=" in body:  # Lean-style definition: take the body after :=
        body = body.split(":=", 1)[1].strip()
        if re.search(r"[-/÷%]", re.sub(r"--[^\n]*", "", body)):
            raise SIRerror("typed arithmetic requires the Lean bridge")
    # Strip Lean comments line by line: a -- comment on its own line
    # before the expression must not truncate the whole body.
    body = "\n".join(line.split("--")[0] for line in body.splitlines()).strip()
    if not body:
        raise SIRerror("empty model expression")
    return parse_expression(body)
