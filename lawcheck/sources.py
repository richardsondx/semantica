"""Extract complete operative text of the named provisions from Justice Canada XML."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).parent
REV = '37bd482b1bbcff2da542853f6b14c7cf5b6f836f'
UNITS = {'E-2.01': [('3', None)], 'L-2': [('184', None), ('184.01', None),
                                         ('230', '(1.1)'), ('235', '(1)')]}


def build(files):
    records = {}
    for name, file in zip(UNITS, files, strict=True):
        raw = Path(file).read_bytes()
        root = ET.fromstring(raw)
        for section, sub in UNITS[name]:
            node, = [s for s in root.findall('./Body//Section') if s.findtext('Label') == section]
            if sub:
                node, = [s for s in node.findall('Subsection') if s.findtext('Label') == sub]
            pieces = [''.join(c.itertext()) for c in node if c.tag in ('Text','Paragraph','ContinuedSection','ContinuedSubsection')]
            assert set(c.tag for c in node) <= {'Text','Paragraph','ContinuedSection','ContinuedSubsection','MarginalNote','Label','HistoricalNote'}
            records[section+(sub or '')] = dict(
                url=f'https://raw.githubusercontent.com/justicecanada/laws-lois-xml/{REV}/eng/acts/{name}.xml',
                sha256=hashlib.sha256(raw).hexdigest(), current=root.attrib['{http://justice.gc.ca/lims}current-date'],
                text=' '.join(' '.join(pieces).split()))
    return json.dumps(records,ensure_ascii=False,indent=2)+'\n'


if __name__=='__main__':
    sys.stdout.write(build(sys.argv[1:]))
