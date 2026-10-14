"""Prepare the complete 117-root storage-argument comparison, with real callees."""
from pathlib import Path
import concurrent.futures, gzip, hashlib, json, os, resource, subprocess, sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-trusted-storage-20261014';R=ROOT/'results/u-trusted-storage-20261014'
IMAGE=ROOT/'.build/p-remaining-bindings-bulk-20261014/image'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
env={k:v for k,v in os.environ.items()if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
rows=json.loads(gzip.decompress((R/'selection.json.gz').read_bytes()));assert len(rows)==117
prefixes=json.loads(gzip.decompress((R/'final-prefixes.json.gz').read_bytes()))
original=gzip.decompress((ROOT/'results/wk-busybox-open-scope-20261014T181433Z/field-authority.tsv.gz').read_bytes())
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True)
 (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
 p.check_returncode();return p.stdout.decode()
def prepare(row):
 i=str(row['id']);d=B/i;d.mkdir(parents=True,exist_ok=True);result=[]
 # Restore the measured post-lowering unit, never a 54-MB unlowered image
 # prefix per root. At most two workers keep one root's IR each. The cache
 # already owns these inputs; checked phases retain only objects and tables.
 prefix=prefixes[i];identity=prefix['blob']
 blob=ROOT/'results/wk-cache/blobs'/identity[:2]/(identity+'.gz')
 decoded=gzip.decompress(blob.read_bytes())
 assert hashlib.sha256(decoded).hexdigest()==identity
 (d/'with-entry.bc').write_bytes(decoded);del decoded
 run(i+'-strip',[ROOT/'.build/u-boundary-nullability-20261014/strip',d/'with-entry.bc',d/'source.bc'])
 (d/'with-entry.bc').unlink()
 for arm in ('before','after'):
  label=i+'-'+arm
  try:
   report=run(label+'-driver',[B/('driver-'+arm),'--input',d/'source.bc','--entry',row['function'],
       '--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/(arm+'-driver.bc')])
   run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'-driver.bc'),'-o',d/(arm+'.o')])
   run(label+'-fields',[ROOT/'.build/u-scalar-storage-authority-20261014/field-tool-final','--input',d/(arm+'-driver.bc'),
       '--btf',IMAGE/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.sites')])
   header=b'function\tbtf_id\toffset\tsize\n';names=btf_strings((d/(arm+'.o')).read_bytes())
   fields={l for data in ((d/(arm+'.source.fields')).read_bytes(),original)for l in data.splitlines()
       if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}
   (d/(arm+'.fields')).write_bytes(header+b''.join(l+b'\n'for l in sorted(fields)))
   result.append(dict(id=row['id'],function=row['function'],arm=arm,compiled=True,
       sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest(),storage_inputs=report.splitlines()))
  except subprocess.CalledProcessError as error:
   result.append(dict(id=row['id'],function=row['function'],arm=arm,compiled=False,rc=error.returncode,argv=error.cmd))
 if all(x['compiled']for x in result):
  # Both object/table phases passed: these derived intermediates are no
  # longer needed for the scoped KVM load. Raw commands stay compressed.
  for arm in ('before','after'):
   for suffix in ('-driver.bc','.scalar','.source.fields','.sites'):
    (d/(arm+suffix)).unlink(missing_ok=True)
  if int(i) not in (3565,4739):(d/'source.bc').unlink() # read-only control inputs
 print(i,row['function'],[(x['arm'],x['compiled'],x.get('storage_inputs'))for x in result],flush=True)
 return result
records=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 for result in pool.map(prepare,rows):records.extend(result)
assert len(records)==234
(B/'objects.json').write_text(json.dumps(records));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
print('prepared',sum(x['compiled']for x in records),'of',len(records),flush=True)
