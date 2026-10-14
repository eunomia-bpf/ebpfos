"""Paired typing and scoped code generation for the twenty WK ownership roots."""
from pathlib import Path
import gzip, json, subprocess, os, sys, hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-boundary-nullability-20261014';R=ROOT/'results/u-boundary-nullability-20261014'
P=ROOT/'.build/wk-busybox-open-scope-20261014T144219Z';IMAGE=ROOT/'.build/p-native-unused-bulk-20261014/image'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
rows=json.loads((B/'rows.json').read_text());recipes=json.load(gzip.open(R/'prefixes.json.gz','rt'));assert len(rows)==20
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
def run(i,label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(str(i)+'-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout
records=[]
for row in rows:
 i=str(row['id']);d=B/i;recipe=recipes[i];pair=[]
 for arm,plugin in [('before',B/'before.so'),('after',B/'types.so')]:
  args=[a.replace(str(P/'types.so'),str(plugin))for a in recipe['argv']];assert str(plugin) in ' '.join(args)
  args[-3]=str(d/(arm+'-prefix.bc'));args[-1]=str(d/(arm+'.bc'));run(i,arm+'-types',args);unit=d/(arm+'.bc')
  run(i,arm+'-strip',[B/'strip',unit,d/(arm+'-source.bc')])
  unit=d/(arm+'-driver.bc');run(i,arm+'-driver',[ROOT/'.build/v-typed-entry-group-20261014/driver','--input',d/(arm+'-source.bc'),'--entry',row['function'],'--btf',IMAGE/'vmlinux','--out',unit])
  run(i,arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',unit,'-o',d/(arm+'.o')])
  run(i,arm+'-fields',[P/'field-tool','--input',unit,'--btf',IMAGE/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.sites')])
  names=btf_strings((d/(arm+'.o')).read_bytes());header=b'function\tbtf_id\toffset\tsize\n'
  fields={x for x in(d/(arm+'.source.fields')).read_bytes().splitlines()if x and x!=header.strip()and(x.split()[0]in names or b'__wk_btf_'+x.split()[0].hex().encode()in names)}
  (d/(arm+'.fields')).write_bytes(header+b''.join(x+b'\n'for x in sorted(fields)))
  run(i,arm+'-ir',['llvm-dis-18',unit,'-o','-'])
  pair.append(dict(id=row['id'],function=row['function'],arm=arm,sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest()))
 assert(d/'before.fields').read_bytes()==(d/'after.fields').read_bytes(),row['function']
 print(row['function'],pair[0]['sha256']!=pair[1]['sha256'],flush=True);records.extend(pair)
(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
