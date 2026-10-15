"""One paired compilation for all 17 current ownership failures."""
from pathlib import Path
import gzip,hashlib,json,os,subprocess,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-forwarding-20261015';R=ROOT/'results/u-native-forwarding-20261015';C=ROOT/'results/wk-cache';W=ROOT/'results/wk-busybox-open-scope-20261014T200028Z'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
latest=[json.loads(x)for x in gzip.open(ROOT/'results/wk-busybox-open-scope-20261014T221552Z/per-function.jsonl.gz','rt')]
rows=[x for x in latest if x.get('owner')=='U'and x.get('normalized_cause','').startswith('ownership:')];assert len(rows)==17
recipes=json.load(gzip.open(ROOT/'results/u-mandatory-native-inputs-20261015/recipes.json.gz','rt'))
env={k:v for k,v in os.environ.items()if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=str(ROOT/'.build/p-native-next-layer-bulk-20261014/image/vmlinux')
authority=gzip.decompress((W/'field-authority.tsv.gz').read_bytes());header=b'function\tbtf_id\toffset\tsize\n'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
objects=[]
for row in rows:
 id=str(row['id']);d=B/id;d.mkdir(exist_ok=True);recipe=recipes[id+'/lower/types'];blob=recipe['recipe']['inputs']['unit'];data=gzip.decompress((C/'blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==blob
 (d/'incoming.bc').write_bytes(data);run(id+'-strip',[B/'strip',d/'incoming.bc',d/'source.bc']);(d/'incoming.bc').unlink()
 (R/(id+'-source.bc.gz')).write_bytes(gzip.compress((d/'source.bc').read_bytes()))
 for arm in ['before','after']:
  run(id+'-'+arm+'-types',['opt-18','-load-pass-plugin='+str(B/('types-'+arm+'.so')),'-load-pass-plugin='+str(B/'abi.so'),'-passes=ebpfos-btf-object-types,ebpfos-abi-debug,verify',d/'source.bc','-o',d/(arm+'-types.bc')])
  report=run(id+'-'+arm+'-driver',[B/'driver','--input',d/(arm+'-types.bc'),'--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/(arm+'.bc')])
  run(id+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')])
  for suffix in ['-types.bc','.bc']:
   p=d/(arm+suffix);(R/(id+'-'+arm+suffix+'.gz')).write_bytes(gzip.compress(p.read_bytes()));p.unlink()
  names=btf_strings((d/(arm+'.o')).read_bytes());fields={l for l in authority.splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}
  if arm=='before':table=header+b''.join(l+b'\n'for l in sorted(fields))
  (d/(arm+'.fields')).write_bytes(table)
  objects.append(dict(id=row['id'],function=row['function'],arm=arm,object_sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest(),authority_sha256=hashlib.sha256(table).hexdigest(),source_blob=blob,driver=report.splitlines()))
 (d/'source.bc').unlink();print(row['function'],objects[-1]['driver'],flush=True)
(B/'objects.json').write_text(json.dumps(objects));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(objects).encode()));(R/'membership.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
print('group17 compiled pairs',len(objects),flush=True)
