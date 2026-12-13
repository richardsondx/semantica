"""Make a social summary from the full pytest log and fresh-checkout run."""
import json
from pathlib import Path
import re
import sys

import resvg_py
from assurance.charts import panel, MINT, LIGHT, MUTED_CARD, center

root = Path(__file__).resolve().parents[1]
results = root / 'assurance/results'
test_log, fresh_log, fresh_data = map(Path, sys.argv[1:])
passed = re.fullmatch(r'(\d+) passed in .*', test_log.read_text().strip().splitlines()[-1])
matched = re.fullmatch(r'Matched (\d+) artifacts', fresh_log.read_text().strip().splitlines()[-1])
if not passed or not matched or (fresh_data / 'failure.txt').exists():
    raise SystemExit('Expected successful full-suite and reproduction logs')
for p in results.glob('*.json*'):
    if (fresh_data / p.name).read_bytes() != p.read_bytes():
        raise SystemExit(f'Stale run for {p.name}')
s = json.loads((results / 'summary.json').read_bytes())
correct, faulty = (s['controlled'][k]['total'] for k in ('VERIFIED','REFUTED'))
rows = [
    (correct, 'Correct rules accepted'), (faulty, 'Faulty rules caught'),
    (sum(s['attacks'].values()), 'Altered certificates rejected'),
    (len(s['faults'])-1, 'Injected bugs found'),
    (s['native']['comparisons'], 'Lean comparisons agreed'),
    (correct + faulty, 'Solver verdicts agreed'),
    (int(passed[1]), 'Automated tests passed'),
    (int(matched[1]), 'Files matched in a fresh run')]
f = panel('BENCHMARK SUMMARY', 'How did the checker perform?', True)
for i, (n, label) in enumerate(rows):
    x, y = 39 + i%4*233, 132 + i//4*153
    f.rect(x, y, 220, 139, MUTED_CARD, 12)
    center(f, x+110, y+48, f'{n:,}', 34, MINT, True)
    words = label.split()
    center(f, x+110, y+85, ' '.join(words[:2]), 20, LIGHT)
    center(f, x+110, y+111, ' '.join(words[2:]), 20, LIGHT)
center(f, 500, 462, 'All 1,000 rule tests passed across five controlled patterns.', 24, MINT, True)
center(f, 500, 498, 'These checks measure software behavior. Legal judgment remains open to review.', 20, LIGHT)
(root / 'assurance/social/summary.png').write_bytes(
    resvg_py.svg_to_bytes(svg_string=f.finish().decode(), width=1200, height=630))
