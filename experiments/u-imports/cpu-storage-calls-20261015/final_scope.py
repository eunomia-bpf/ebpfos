"""Final paired KVM scope uses output from the normal compiler pipeline."""
from pathlib import Path
import gzip,json,sys,tarfile
sys.path.insert(0,str(Path(__file__).resolve().parent));from prepare import B,R
with tarfile.open(R/'adapter-scope.tar.gz','w:gz')as archive:
 for p in sorted(R.glob('scope-*.gz')):archive.add(p,arcname=p.name);p.unlink()
 archive.add(R/'objects.json.gz',arcname='objects.json.gz')
rows=json.loads((B/'objects.json').read_text());checks=json.load(gzip.open(R/'integration.json.gz','rt'))
for row in rows:
 if row['arm']=='after':
  d=B/str(row['id']);(d/'after.o').write_bytes((d/'product.o').read_bytes());row['object_sha256']=next(x['product_sha256']for x in checks if x['id']==row['id'])
(B/'objects.json').write_text(json.dumps(rows));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
exec(Path(__file__).with_name('scope.py').read_text())
