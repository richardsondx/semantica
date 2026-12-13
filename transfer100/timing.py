"""Post-exposure timing diagnostics. Run with python -m transfer100.timing."""
from dataclasses import asdict
import json

from semantica.deadlines import extract_time_clauses, needs_time_evidence
from .run import HERE


def audit():
    sample = json.loads((HERE/'sample.json').read_text())
    original = json.loads((HERE/'first.json').read_text())['rows']
    results = []
    for item, old in zip(sample, original):
        if item['title'] != old['title']:
            raise ValueError('Source order changed')
        text = item['text']
        observations = [dict(asdict(c), excerpt=text[slice(*c.span)])
                        for c in extract_time_clauses(text)]
        results.append(dict(title=item['title'], clauses=observations,
                            needs_evidence=needs_time_evidence(text),
                            original=old['compositional']))
    return dict(with_clause=sum(bool(r['clauses']) for r in results),
                sitting=sum(any(c['quantity']=='sitting_day_index' for c in r['clauses'])
                            for r in results),
                needs_evidence=sum(r['needs_evidence'] for r in results),
                rows=results)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2, ensure_ascii=False))
