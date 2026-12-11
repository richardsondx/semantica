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
  | (?P<num>\d+)
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<ws>\s+)
""", re.VERBOSE)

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

    def parse_atom(self) -> Expr:
        kind, val = self.next()
        if (kind, val) == ("logic", "("):
            e = self.parse_unless()
            if self.next() != ("logic", ")"):
                raise SIRerror("missing closing parenthesis")
            return e
        if kind == "ident" and val in ("must", "may", "must_not") \
                and self.peek() == ("logic", "("):
            self.next()
            inner = self.parse_unless()
            if self.next() != ("logic", ")"):
                raise SIRerror("missing closing parenthesis after modality")
            mode = {"must": "obligation", "may": "permission",
                    "must_not": "prohibition"}[val]
            return Expr.modal(mode, inner)
        if (kind, val) == ("logic", "true"):
            return Expr.const(True)
        if (kind, val) == ("logic", "false"):
            return Expr.const(False)
        if kind == "num":
            # Flipped comparison: 18 ≤ age means age ≥ 18. Real Lean
            # code writes thresholds on either side; the meaning is
            # the same, so the parser normalizes it instead of
            # refusing a faithful model for its notation.
            op_kind, op_val = self.peek()
            if op_kind != "op":
                raise SIRerror("a bare number is not a model expression")
            self.next()
            ikind, ival = self.next()
            if ikind != "ident":
                raise SIRerror("flipped comparison needs an identifier "
                               "on the right side")
            op = _OP_NORM.get(op_val, op_val)
            return Expr.compare(ival, _FLIP_OP[op], int(val))
        if kind != "ident":
            raise SIRerror(f"expected identifier, got {val!r}")
        op_kind, op_val = self.peek()
        if op_kind == "op":
            self.next()
            nkind, nval = self.next()
            if nkind != "num":
                raise SIRerror("comparison right side must be a number in the supported fragment")
            return Expr.compare(val, _OP_NORM.get(op_val, op_val), int(nval))
        return Expr.var(val)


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
