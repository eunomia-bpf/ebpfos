"""Pair only the four current jump-limit roots, retaining their real callees."""
from pathlib import Path
import gzip, hashlib, json, os, subprocess, sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-verifier-jumps-20261014';R=ROOT/'results/u-verifier-jumps-20261014'
P=ROOT/'.build/wk-busybox-open-scope-20261014T163005Z';IMAGE=ROOT/'.build/p-trace-bindings-bulk-20261014/image'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True)
 (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stderr.decode()
recipes=json.load(gzip.open(R/'all-recipes.json.gz','rt'));rows=json.loads((B/'rows.json').read_text());assert len(rows)==4
records=[];header=b'function\tbtf_id\toffset\tsize\n'
original_fields=gzip.decompress((ROOT/'results/wk-busybox-open-scope-20261014T163005Z/field-authority.tsv.gz').read_bytes())
for row in rows:
 i=str(row['id']);d=B/i
 d.mkdir(parents=True,exist_ok=True)
 if not (d/'refine-input.bc').exists():
  blob=recipes[i+'/lower/refine']['recipe']['inputs']['unit']
  data=gzip.decompress((ROOT/'results/wk-cache/blobs'/blob[:2]/(blob+'.gz')).read_bytes())
  assert hashlib.sha256(data).hexdigest()==blob
  (d/'refine-input.bc').write_bytes(data)
 for arm in ('before','after'):
  current=d/'refine-input.bc'
  for stage in ('refine','types'):
   args=list(recipes[i+'/lower/'+stage]['argv']);args=[a.replace(str(P/'loop-counts.so'),str(B/(arm+'.so')))for a in args]
   args=[a.replace(str(P/'arg-packets.so'),str(B/('arg-packets-'+arm+'.so')))for a in args]
   args=[a.replace(str(P/'types.so'),str(B/('types-before-refactor.so' if arm=='before' else 'types-final.so')))for a in args]
   args[-3]=str(current);args[-1]=str(d/(arm+'-'+stage+'.bc'));log=run(i+'-'+arm+'-'+stage,args);current=Path(args[-1])
   if stage=='refine':print(row['function'],arm,[l for l in log.splitlines()if 'bounded_loop_callback' in l],flush=True)
  run(i+'-'+arm+'-strip',[ROOT/'.build/u-boundary-nullability-20261014/strip',current,d/(arm+'-source.bc')])
  run(i+'-'+arm+'-driver',[P/'driver','--input',d/(arm+'-source.bc'),'--entry',row['function'],'--btf',IMAGE/'vmlinux','--out',d/(arm+'-driver.bc')])
  current=d/(arm+'-driver.bc')
  run(i+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/(arm+'.o')])
  run(i+'-'+arm+'-fields',[P/'field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.sites')])
  names=btf_strings((d/(arm+'.o')).read_bytes());fields={l for data in ((d/(arm+'.source.fields')).read_bytes(),original_fields)for l in data.splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}
  (d/(arm+'.fields')).write_bytes(header+b''.join(l+b'\n'for l in sorted(fields)))
  records.append(dict(id=row['id'],function=row['function'],arm=arm,sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest()))
 print(row['function'],'changed',records[-2]['sha256']!=records[-1]['sha256'],flush=True)
(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
