"""Experimental paragraph grammar for local service schedules only."""
import re
from semantica.sir import Expr

WORDS = 'zero one two three four five six seven eight nine ten eleven twelve'.split()
NUM = '(?:[1-9][0-9]*|'+'|'.join(WORDS[1:])+')'
PREFIX = {
    'Except as otherwise provided by or under this Division, in respect of every year of employment by an employer, every employee is entitled to and shall be granted a vacation with vacation pay of': 'minimum weeks',
    'An employee is entitled to vacation pay equal to:': 'percent',
    'The applicable number of weeks for the purposes of subsections (1) and (2) is': 'weeks',
}
WAGES = ' of their wages during the year of employment in respect of which they are entitled to the vacation'
THRESHOLD = rf'(?P<n>{NUM}) (?:consecutive )?(?P<unit>months?|years?) of '


def number(token):
    return int(token) if token.isdigit() else WORDS.index(token)


def schedule(text):
    """Return a relation between completed service months and the scheduled amount."""
    if not text.endswith('.'):
        raise ValueError('incomplete list')
    lead, *parts = re.split(r'\(([a-z])\)', text[:-1])
    kind = PREFIX.get(lead.strip())
    if not kind or len(parts) < 4:
        raise ValueError('unsupported introduction or list')
    tiers = []
    for i, (label, clause) in enumerate(zip(parts[::2], parts[1::2])):
        last = i == len(parts)//2-1
        suffix = '' if last else ('; and' if i == len(parts)//2-2 else ';')
        if label != chr(97+i) or not clause.strip().endswith(suffix):
            raise ValueError('invalid list')
        body = clause.strip().removesuffix(suffix)
        if kind == 'weeks':
            pattern = rf'({NUM}) weeks?, if the employee has completed at least {THRESHOLD}continuous employment with the employer'
        else:
            head = rf'({NUM})%'+WAGES if kind == 'percent' else rf'at least ({NUM}) weeks?'
            if kind == 'percent' and i == 0:
                base = re.fullmatch(head, body)
                if not base:
                    raise ValueError('missing unconditional rate')
                tiers.append((0, number(base[1])))
                continue
            pattern = head + (',' if kind == 'percent' else '') + ' if they have completed at least '
            pattern += THRESHOLD + ('employment with the same employer' if i else 'employment')
        match = re.fullmatch(pattern, body)
        if not match:
            raise ValueError('unaccounted clause')
        months = number(match['n']) * (12 if match['unit'].startswith('year') else 1)
        amount = number(match[1])
        if tiers and (months <= tiers[-1][0] or amount <= tiers[-1][1]):
            raise ValueError('non-increasing schedule')
        tiers.append((months, amount))
    # Explicit local premise: highest applicable tier takes precedence.
    relation = Expr.decide([(Expr.compare('months','>=',start), Expr.compare('amount','==',amount))
                            for start,amount in reversed(tiers)], Expr.const(False))
    return kind,tiers,relation
