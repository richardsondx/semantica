"""Extract local time constraints. Never infer a calendar or a decision."""
from dataclasses import dataclass
from datetime import date
import re

from .kernel import KernelResult, check_equivalence, sha256_text
from .sir import Expr, int_domain

# Keep the refusal guard broader than the positive grammar.
_CHANGE = re.compile(
    r'\b(?:(?:longer|shorter|additional|extended|reduced|further|other)\s+'
    r'(?:time|period|deadline)|(?:period|time|deadline)\s+(?:(?:may|can|shall|be|is)\s+)*'
    r'(?:extended|shortened|reduced)|(?:extend|extends|shorten|shortens)\s+'
    r'(?:the|that|this|a)\s+(?:period|time|deadline)|extension\s+of\s+time)\b', re.I)
_SITTING = r'(?:sitting\s+days?|days?\s+on\s+which\s+(?:that|the|each)\s+house\s+is\s+sitting)'
_RULE = re.compile(
    r'\b(?P<phrase>within|at least|not more than|on any of the first|comes into force)'
    r'\s+(?P<count>[1-9]\d{0,3})\s+(?P<unit>'+_SITTING+r'|days?)\s+'
    r'(?P<direction>after|before)\s+(?P<event>[^,.;—]+)', re.I)


def needs_time_evidence(text):
    return bool(_CHANGE.search(text) or re.search(r'\b'+_SITTING+r'\b', text, re.I))


@dataclass(frozen=True)
class TimeClause:
    span: tuple
    quantity: str
    comparison: str
    count: int
    direction: str
    event: str
    dependencies: tuple


def extract_time_clauses(text):
    """Local observations with original offsets, including unresolved modifiers."""
    changes = tuple(m.group() for m in _CHANGE.finditer(text))
    for m in _RULE.finditer(text):
        phrase = ' '.join(m['phrase'].lower().split())
        sitting = 'sitting' in m['unit'].lower()
        if (phrase == 'on any of the first') != sitting:
            continue
        if re.search(r'\b(?:not(?!\s+more\s+than)|never|no)\b', text[:m.start()], re.I):
            continue
        event = re.split(r'\s+(?:or|and|unless|except|if)\b', m['event'], flags=re.I)[0].strip()
        if not event:
            continue
        op = {'at least': '>=', 'comes into force': '=='}.get(phrase, '<=')
        unit = 'sitting_day_index' if sitting else 'days'
        deps = changes + (('House sitting calendar',) if sitting else ())
        yield TimeClause((m.start(), m.start('event')+len(event)), unit, op,
                         int(m['count']), m['direction'].lower(), event, deps)


@dataclass(frozen=True)
class PeriodDecision:
    source_sha256: str
    authority: str
    evidence: str
    effective: date
    expires: date
    days: int  # final period, including a documented decision to retain the default


def check_period(text, as_of, decisions, candidate_days):
    """Compare just the local inclusive bound, given a reviewer-attested decision.

    No certificate about a full provision, event, legal authority or calendar.
    """
    from .priority import unresolved_scope
    clauses = list(extract_time_clauses(text))
    if len(clauses) != 1 or len(clauses[0].dependencies) != 1:
        return KernelResult('INSUFFICIENT', ['Need one time clause and one period decision'])
    clause = clauses[0]
    change = ' '.join(clause.dependencies[0].lower().split())
    if (clause.quantity != 'days' or
            (clause.comparison, clause.direction, change) not in
            [('<=', 'after', 'longer period'), ('>=', 'before', 'shorter period')]
            or unresolved_scope(_CHANGE.sub('', text))
            or type(candidate_days) is not int or not 0 <= candidate_days <= 9999):
        return KernelResult('UNSUPPORTED', ['Unsupported scope, adjustment or candidate'])
    # Bind the modifier to this clause. A longer period mentioned in an
    # unrelated sentence must never be applied as an extension.
    before, after = text[:clause.span[0]], text[clause.span[1]:]
    if change == 'longer period':
        link = re.match(r'[ ,—]*or\s+within\s+(?:any|a)\s+longer\s+period\s+'
                        r'that\s+the\s+([a-z ]+?)\s+allows\b(?=[,. ]|$)', after, re.I)
    else:
        link = re.match(r'[ ,]*unless\s+the\s+([a-z ]+?)\s+authorizes\s+a\s+shorter\s+period[.]?$',
                        after.strip(), re.I)
    if not link or re.search(r'\b(?:never|not|unless|except)\b', before, re.I):
        return KernelResult('UNSUPPORTED', ['Cannot bind adjustment to the extracted limit'])
    if type(as_of) is not date or not decisions:
        return KernelResult('INSUFFICIENT', ['Supply the date of application'])
    if any(not isinstance(d, PeriodDecision) or type(d.effective) is not date
           or type(d.expires) is not date or d.effective >= d.expires
           or not isinstance(d.authority, str) or not isinstance(d.evidence, str)
           for d in decisions):
        return KernelResult('INSUFFICIENT', ['Malformed period decision'])
    active = [d for d in decisions if d.source_sha256 == sha256_text(text)
              and d.effective <= as_of < d.expires]
    if len(active) != 1:
        return KernelResult('INSUFFICIENT', ['Need exactly one active source-bound decision'])
    d = active[0]
    if (d.authority.strip().casefold() != link[1].strip().casefold() or not d.evidence.strip() or type(d.days) is not int
            or not 1 <= d.days <= 9999 or
            (d.days < clause.count if change == 'longer period' else d.days > clause.count)):
        return KernelResult('INSUFFICIENT', ['Missing evidence or incompatible decision'])
    def bound(n):
        return Expr.compare('days', clause.comparison, n)
    end = max(candidate_days, d.days, clause.count)+1
    result = check_equivalence(bound(d.days), bound(candidate_days), int_domain('days',0,end))
    result.reasons.append(f'Local bound only, days 0–{end} {clause.direction} {clause.event}. '
                          f'Declared by {d.authority} on supplied evidence {sha256_text(d.evidence)}. '
                          f'Original {clause.count}, effective {d.days} on {as_of}.')
    return result
