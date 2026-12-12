"""Specification only. No imports from the implementation under test."""
from itertools import product


def worlds(quantity, flags):
    limit = 168 if quantity == 'hours' else 150
    for n in range(limit + 1):
        for bits in product((False, True), repeat=len(flags)):
            yield {quantity: n, **dict(zip(flags, bits))}


def cases():
    """For each source, two faithful rewrites and three deliberate edits.
    Each tuple carries a surface expression and its separate Python truth rule.
    """
    for n in range(16, 56):
        yield from _bound(n)


def _bound(n):
    hi = n + 27
    yield ('age', n, 'age', (), f'A person is {n} years of age or older.', [
        (f'age >= {n}', lambda age: age >= n),
        (f'age > {n-1}', lambda age: age > n-1),
        (f'age > {n}', lambda age: age > n),
        (f'age >= {n-1}', lambda age: age >= n-1),
        (f'age <= {n}', lambda age: age <= n)])
    yield ('hours', n, 'hours', (), f'An employee shall work at most {n} hours per week.', [
        (f'must(hours <= {n})', lambda hours: hours <= n),
        (f'must(hours < {n+1})', lambda hours: hours < n+1),
        (f'must(hours < {n})', lambda hours: hours < n),
        (f'must(hours <= {n+1})', lambda hours: hours <= n+1),
        (f'must(hours >= {n})', lambda hours: hours >= n)])
    yield ('interval', n, 'age', (), f'The applicant is at least {n} but under {hi} years of age.', [
        (f'age >= {n} ∧ age < {hi}', lambda age: n <= age < hi),
        (f'age <= {hi-1} ∧ age > {n-1}', lambda age: age <= hi-1 and age > n-1),
        (f'age > {n} ∧ age < {hi}', lambda age: n < age < hi),
        (f'age >= {n} ∧ age <= {hi}', lambda age: n <= age <= hi),
        (f'age >= {n} ∨ age < {hi}', lambda age: age >= n or age < hi)])
    yield ('citizenship', n, 'age', ('citizen',),
           f'A person who is a Canadian citizen and who is {n} years of age or older is eligible.', [
        (f'age >= {n} ∧ citizen', lambda age, citizen: age >= n and citizen),
        (f'citizen ∧ age > {n-1}', lambda age, citizen: citizen and age > n-1),
        (f'age >= {n}', lambda age, citizen: age >= n),
        (f'age >= {n} ∨ citizen', lambda age, citizen: age >= n or citizen),
        (f'age >= {n} ∧ ¬citizen', lambda age, citizen: age >= n and not citizen)])
    yield ('exception', n, 'age', ('parent', 'guardian'),
           f'A person under {n} shall not enter unless accompanied by a parent or guardian.', [
        (f'age >= {n} ∨ parent ∨ guardian', lambda age, parent, guardian: age >= n or parent or guardian),
        (f'guardian ∨ parent ∨ age > {n-1}', lambda age, parent, guardian: guardian or parent or age > n-1),
        (f'age >= {n} ∨ parent', lambda age, parent, guardian: age >= n or parent),
        (f'age >= {n} ∨ (parent ∧ guardian)', lambda age, parent, guardian: age >= n or (parent and guardian)),
        (f'age > {n} ∨ parent ∨ guardian', lambda age, parent, guardian: age > n or parent or guardian)])
