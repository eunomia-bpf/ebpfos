"""Offer the current-prefix load gains through the common entry pipeline."""
from pathlib import Path
import csv,gzip,hashlib,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
SOURCE=ROOT/'results/wk-open-image-20261018T152115Z'
RAW=SOURCE/'object-closure'/OUT.name/'entry-offers';RAW.mkdir(parents=True,exist_ok=True)
BUILD=ROOT/'.build/wk-whole-kernel/wk-current-gains-entry-20261018T2041Z';BUILD.mkdir(exist_ok=True)
snapshot=json.loads(gzip.decompress((RAW.parent/'input-snapshot.json.gz').read_bytes()))
rows={}
for i in range(snapshot['publication']['batch']+1):
 with gzip.open(SOURCE/'batches'/f'{i:04d}'/'per-function.jsonl.gz','rt')as f:rows.update((r['function'],r)for r in map(json.loads,f))
selected=[r for r in table_rows(OUT,'gain-link-status')if r['linked']=='0']
with zipfile.ZipFile(SOURCE/'printk-entry-check/consumed-inputs.zip')as z:
 for name in z.namelist():
  if name.startswith('build/runtime-tools/'):
   p=BUILD/name.removeprefix('build/');p.parent.mkdir(exist_ok=True);p.write_bytes(z.read(name));p.chmod(0o755)
manifest=[]
for entry in selected:
 row=rows[entry['function']];index=row['id'];data=gzip.decompress((SOURCE/'units'/(str(index)+'.bc.gz')).read_bytes())
 (BUILD/(str(index)+'.bc')).write_bytes(data)
 manifest.append(dict(id=index,function=row['function'],module='whole-image prefix admission gains',status='retained',ir_sha256=hashlib.sha256(data).hexdigest(),source_btf='/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux',source_authority=str(SOURCE/'field-authority.tsv.gz')))
(BUILD/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode(),mtime=0))
command=json.loads(gzip.decompress((SOURCE/'printk-entry-check/prepare-command.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
prior=str(ROOT/'.build/wk-whole-kernel/wk-printk-entry-check-20261018T1705Z')
command=[s.replace(prior,str(BUILD)).replace(str(SOURCE/'printk-entry-check/prepared'),str(RAW/'prepared'))for s in command]
command[command.index('--jobs')+1]='4'
p=subprocess.run(command,capture_output=True)
(RAW/'prepare-command.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
(RAW/'entry_offers.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
p.check_returncode()
prepared=json.loads((BUILD/'prepared/functions.json').read_text())
ids={r['function']:r['id']for r in manifest}
table(OUT,'entry-offers',[dict(function=r['function'],id=ids[r['function']],status=r['status'],reason=r.get('reason',''),stage=r.get('stage',''),new_links=0)for r in prepared])
table(OUT,'entry-offer-counts',[dict(offered=len(selected),emitted=sum(r['status']=='emitted'for r in prepared),refused=sum(r['status']!='emitted'for r in prepared),new_KVM_calls=0,new_links=0)])
(RAW/'state.json.gz').write_bytes(gzip.compress(json.dumps(dict(build=str(BUILD),raw=str(RAW),out=str(OUT),offered=len(selected))).encode(),mtime=0))
print(json.dumps(dict(offered=len(selected),emitted=sum(r['status']=='emitted'for r in prepared),build=str(BUILD))),flush=True)
