"""Restore only the twenty selected pre-type units from WK's content cache."""
from pathlib import Path
import gzip, json, re, zipfile

ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-guarded-object-inputs-20261014'
R = ROOT / 'results/u-guarded-object-inputs-20261014'
CACHE = ROOT / 'results/wk-cache'
B.mkdir(parents=True, exist_ok=True); R.mkdir(parents=True, exist_ok=True)
rows = json.load(gzip.open(R / 'selection.json.gz', 'rt'))
assert len(rows) == 20 and all(row['owner'] == 'U' and row['normalized_cause'].startswith('ownership:') for row in rows)
(B / 'rows.json').write_text(json.dumps(rows))
selected = {str(row['id']) for row in rows}
manifest = json.load(gzip.open(CACHE / 'manifests/wk-busybox-open-scope-20261014T144219Z.json.gz', 'rt'))
recipes = {}
for key in manifest['records']:
    with zipfile.ZipFile(CACHE / 'records' / key[:2] / (key + '.zip')) as archive:
        record = json.loads(archive.read('record.json'))
        if record['recipe']['kind'] != 'lower/types': continue
        log = archive.read('log.gz')
        argv = json.loads(gzip.decompress(log).splitlines()[0])['argv']
        match = re.search(r'/(loads|source-units)/(\d+)/types.bc$', argv[-1])
        if not match or match[2] not in selected: continue
        i = match[2]
        if i in recipes and recipes[i]['location'] == 'loads': continue
        unit = record['recipe']['inputs']['unit']
        recipes[i] = dict(record=key, unit=unit, location=match[1], argv=argv)
        destination = B / i; destination.mkdir(exist_ok=True)
        (destination / 'prefix.bc').write_bytes(gzip.decompress((CACHE / 'blobs' / unit[:2] / (unit + '.gz')).read_bytes()))
        (R / (i + '-recipe.gz')).write_bytes(log)
assert set(recipes) == selected
(R / 'prefixes.json.gz').write_bytes(gzip.compress(json.dumps(recipes).encode()))
print('restored', len(recipes))
