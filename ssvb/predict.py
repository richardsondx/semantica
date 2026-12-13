"""Unlabeled runner. No oracle or expected labels in this process."""
import json
from pathlib import Path
import sys

from semantica.kernel import check_ambiguity, check_equivalence
from semantica.parser import parse_model_text
from semantica.sir import Domain


def predict(row):
    try:
        domain = Domain({name: dict(type='bool' if type(vals[0]) is bool else 'int',
                                    values=vals) for name, vals in sorted(row['domain'].items())})
        readings = [parse_model_text(s) for s in row['references']]
        result = check_ambiguity(readings, domain)
        if result is None:
            result = check_equivalence(readings[0], parse_model_text(row['candidate']), domain)
        return dict(id=row['id'], state=result.state, witness=result.counterexample)
    except Exception as exc:
        return dict(id=row['id'], state='ERROR', witness=None, reason=type(exc).__name__)


if __name__ == '__main__':
    src, dest = map(Path, sys.argv[1:])
    with src.open() as stream, dest.open('x') as output:
        for line in stream:
            print(json.dumps(predict(json.loads(line)), sort_keys=True), file=output, flush=True)
