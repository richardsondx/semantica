"""Collect the preregistered public sample. Requires the baseline git object."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
BASE = '03bb6de17b8f5df87691a7f0d8e4947e04767051'
REV = '37bd482b1bbcff2da542853f6b14c7cf5b6f836f'


def rank(s):
    return hashlib.sha256(('semantica-transfer-v1/' + s).encode()).hexdigest()


def fetch(url):
    return subprocess.check_output(['curl','-fsSL','--retry','4','--max-time','90',url])


def normalize(s):
    return ' '.join(re.findall(r'\w+', s.casefold()))


def main(cache):
    cache.mkdir(exist_ok=True, parents=True)
    tree = json.loads(fetch('https://api.github.com/repos/justicecanada/laws-lois-xml/git/trees/'+REV+'?recursive=1'))
    if tree['truncated']:
        raise ValueError('incomplete tree')
    old = json.loads(subprocess.check_output(['git','show',BASE+':benchmark100/provisions100.json']))['provisions']
    excluded = {r['url'].split('/acts/')[-1].split('/')[0].lower() for r in old}
    old_titles = {normalize(r['act']) for r in old}
    prior = normalize(subprocess.run(['git','grep','-Ih','.',BASE,'--','*.md','*.json','*.py','*.txt','*.lean','*.tsv','*.jsonl'],
                      check=True, capture_output=True).stdout.decode(errors='replace'))
    paths = sorted((r for r in tree['tree'] if r['path'].startswith('eng/acts/')
                    and r['path'].endswith('.xml') and Path(r['path']).stem.lower() not in excluded),
                   key=lambda r:rank(r['path']))

    def get(item):
        path = item['path']
        file = cache / Path(path).name
        url = f'https://raw.githubusercontent.com/justicecanada/laws-lois-xml/{REV}/'+quote(path)
        raw = file.read_bytes() if file.exists() else fetch(url)
        if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=item['sha']:
            raise ValueError(path)
        file.write_bytes(raw)
        root = ET.fromstring(raw)
        title = root.findtext('./Identification/ShortTitle') or root.findtext('./Identification/LongTitle')
        if not title or normalize(title) in old_titles or normalize(title) in prior:
            return []
        records = []
        for el in root.findall('./Body//Text'):
            text = ' '.join(''.join(el.itertext()).split())
            if not (65 <= len(text) <= 600 and text.endswith('.') and re.search(r'\b\d+ days?\b',text,re.I)):
                continue
            if normalize(text) in prior:
                continue
            records.append(dict(title=title, url=url, blob=item['sha'], text=text))
        return sorted(records,key=lambda r:rank(r['text']))

    found, templates, titles = [], set(), set()
    with ThreadPoolExecutor(6) as pool:
        for i in range(0,len(paths),24):
            for records in pool.map(get,paths[i:i+24]):
                for row in records:
                    template = re.sub(r'\d+','#',normalize(row['text']))
                    title = normalize(row['title'])
                    if title not in titles and template not in templates:
                        found.append(row)
                        titles.add(title)
                        templates.add(template)
                        break
                if len(found)==100:
                    (HERE/'sample.json').write_text(json.dumps(found,indent=2,ensure_ascii=False)+'\n')
                    return
            print(i+24,len(found),flush=True)
    raise ValueError(f'Insufficient sample: {len(found)}')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
