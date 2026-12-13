"""Create the pre-selection commitment. Cannot overwrite an existing freeze."""
import json
from pathlib import Path
import subprocess
from .verify import digest

root = Path('../semantica-review/ssvb')
files = subprocess.check_output(['git','ls-files','semantica','rules','ssvb','benchmark',
                                 'benchmark100','benchmark_sclb','transfer100','assurance'],text=True).splitlines()
files += [str(root/k) for k in ['kit-v1.md','manifest-v1.json','regression.log','proof.log']]
files += ['../semantica-review/SSVB-HANDOVER-STAGE1.md']
banned = {'dev-a','dev-b','dev-c'}
for path,name in [('benchmark/corpus.json','entries'),('benchmark100/provisions100.json','provisions'),
                  ('benchmark_sclb/manifest.json','cases'),('transfer100/sample.json',None)]:
    data = json.loads(Path(path).read_text())
    for row in (data[name] if name else data):
        banned.update(row[k] for k in ('id','title','url','name','source','act') if row.get(k))
assert '459 passed' in (root/'regression.log').read_text()
assert 'Integrity controls passed' in (root/'proof.log').read_text()
assert not subprocess.check_output(['git','status','--porcelain'])
record = dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
              banned=sorted(banned), files={f:digest(Path(f)) for f in files})
with (root/'freeze.json').open('x') as out:
    json.dump(record,out,indent=2,sort_keys=True)
print(record['commit'],len(files),digest(root/'freeze.json'))
