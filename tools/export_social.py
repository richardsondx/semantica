"""Export the README figures for sharing. Requires resvg-py==0.5.0."""
from hashlib import sha256
import json
from pathlib import Path

import resvg_py

root = Path(__file__).resolve().parents[1] / 'assurance'
out = root / 'social'
out.mkdir(exist_ok=True)
hashes = {}
for path in sorted((root / 'results').glob('*.svg')):
    if path.stem == 'baseline':
        continue  # Short supplementary chart
    target = out / (path.stem + '.png')
    target.write_bytes(resvg_py.svg_to_bytes(svg_string=path.read_text(), width=1200, height=630))
    for item in (path, target):
        hashes[str(item.relative_to(root))] = sha256(item.read_bytes()).hexdigest()
(out / 'hashes.json').write_text(json.dumps(hashes, indent=2, sort_keys=True) + '\n')
