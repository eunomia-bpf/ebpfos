"""Restore complete final load units; preserve their real Linux callees."""
from pathlib import Path
import gzip, json, subprocess, hashlib
ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-bound-native-callers-20261014'
R = ROOT / 'results/u-bound-native-callers-20261014'
C = ROOT / 'results/wk-cache'
B.mkdir(exist_ok=True); R.mkdir(exist_ok=True)
rows = json.load(gzip.open(ROOT / 'results/u-literal-native-imports-20261014/selection.json.gz', 'rt'))
units = json.load(gzip.open(ROOT / 'results/u-literal-native-imports-20261014/objects.json.gz', 'rt'))
assert len(rows) == len(units) == 11
records = []
for item in units:
    i = str(item['id']); d = B / i; d.mkdir(exist_ok=True)
    h = item['unit']; data = gzip.decompress((C / 'blobs' / h[:2] / (h + '.gz')).read_bytes())
    assert hashlib.sha256(data).hexdigest() == h
    (d / 'complete.bc').write_bytes(data)
    args = [str(B / 'strip-entry'), str(d / 'complete.bc'), str(d / 'source.bc')]
    p = subprocess.run(args, capture_output=True)
    (R / (i + '-strip-entry.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=p.returncode)).encode() + b'\n' + p.stdout + p.stderr))
    p.check_returncode()
    records.append(dict(id=item['id'], function=item['function'], unit=h))
(B / 'rows.json').write_text(json.dumps(rows))
(R / 'final-restored.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
