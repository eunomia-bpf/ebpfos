"""Recompile only the eight published infinite-loop roots, with real callees."""
from pathlib import Path
import gzip,json,subprocess,os,hashlib,sys
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-current-loops-20261014';R=ROOT/'results/u-current-loops-20261014';P=ROOT/'.build/wk-busybox-open-scope-20261014T065004Z';W=ROOT/'results/wk-busybox-open-scope-20261014T065004Z';IMAGE=ROOT/'.build/p-native-body-retention-20261014/image'
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
selected=json.load(gzip.open(R/'selection.json.gz','rt'));protocol=json.load(gzip.open(W/'verdict-cache-inputs.json.gz','rt'));authority=gzip.decompress((W/'field-authority.tsv.gz').read_bytes());header=b'function\tbtf_id\toffset\tsize\n'
def run(i,label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(str(i)+'-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stderr.decode()
def one(x):
 i=x['id'];d=B/str(i);h=protocol['objects'][str(i)];data=gzip.decompress((ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==h;(d/'before.o').write_bytes(data)
 row=dict(function=x['function'],id=i,original_object_sha256=h,transformed=False)
 if (d/'memory-lowering.bc').exists():
  current=d/'memory-lowering.bc'
  for stage in ['refine','types']:
   a=json.loads(gzip.decompress((R/(str(i)+'-lower-'+stage+'.gz')).read_bytes()).splitlines()[0])['argv'];a=[z.replace(str(P/'loop-counts.so'),str(B/'after.so')) for z in a];a[-3]=str(current);a[-1]=str(d/('after-'+stage+'.bc'));log=run(i,'after-'+stage,a);current=Path(a[-1])
   if stage=='refine':row['iterator_log']=[s for s in log.splitlines() if s.startswith('finite_memory_loop_iterator ')]
  run(i,'after-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/'after.o'])
 else:
  run(i,'after-source-loop',['opt-18','-load-pass-plugin='+str(B/'after.so'),'-passes=ebpfos-source-loop-iterators,verify',d/'codegen.bc','-o',d/'after-codegen.bc']);current=d/'after-codegen.bc'
  run(i,'after-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/'after.o'])
 row['transformed']=(d/'before.o').read_bytes()!=(d/'after.o').read_bytes()
 for arm in ['before','after']:
  names=btf_strings((d/(arm+'.o')).read_bytes());old={z for z in authority.splitlines() if z and z!=header.strip() and (z.split()[0] in names or b'__wk_btf_'+z.split()[0].hex().encode() in names)}
  if arm=='after':
   run(i,'after-field',[P/'field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',d/'after.scalar','--load-table',d/'after.source.fields','--report',d/'after.sites']);old|={z for z in (d/'after.source.fields').read_bytes().splitlines() if z and z!=header.strip() and (z.split()[0] in names or b'__wk_btf_'+z.split()[0].hex().encode() in names)}
  (d/(arm+'.fields')).write_bytes(header+b''.join(z+b'\n' for z in sorted(old)))
  row[arm+'_sha256']=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest()
 print(x['function'],row['transformed'],row.get('iterator_log',[]),flush=True);return row
with ThreadPoolExecutor(max_workers=2) as p:rows=list(p.map(one,selected))
(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
