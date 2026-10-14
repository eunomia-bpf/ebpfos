from pathlib import Path
import gzip,json,os,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-embedded-native-arguments-20261014';R=ROOT/'results/u-embedded-native-arguments-20261014';P=ROOT/'.build/wk-busybox-open-scope-20261014T112157Z';OLD=ROOT/'results/u-ownership-group-20261014';INPUT=ROOT/'.build/u-ownership-group-20261014';IMAGE=ROOT/'.build/wk-typed-store-20261014T100918Z/image'
rows=json.load(gzip.open(OLD/'current-selection.json.gz','rt'));env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
sys_path=ROOT/'experiments/wk-whole-kernel';import sys;sys.path.insert(0,str(sys_path));from verdict_protocol import btf_strings
(R/'selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
def run(i,label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(str(i)+'-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return (p.stdout+p.stderr).decode(errors='replace')
def one(x):
 i=x['id'];d=B/str(i);d.mkdir(exist_ok=True);out=dict(id=i,function=x['function'],arms={});prefix=INPUT/(str(i)+'-current')/'prefix.bc';cmd=json.loads(gzip.decompress((OLD/(str(i)+'-current-prefix-log.gz')).read_bytes()).splitlines()[0])['argv']
 for arm in ['before','after']:
  args=[a.replace(str(P/'types.so'),str(B/(arm+'.so'))) for a in cmd];args[-3]=str(prefix);args[-1]=str(d/(arm+'-types.bc'));log=run(i,arm+'-types',args);current=d/(arm+'-types.bc')
  if '/source-units/' in cmd[-1]:
   target=d/(arm+'-driver.bc');run(i,arm+'-driver',[P/'driver','--input='+str(current),'--entry='+x['function'],'--btf='+str(IMAGE/'vmlinux'),'--out='+str(target)]);current=target
  run(i,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/(arm+'.o')]);run(i,arm+'-field',[P/'field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.sites')]);names=btf_strings((d/(arm+'.o')).read_bytes());header=b'function\tbtf_id\toffset\tsize\n';fields={z for z in (d/(arm+'.source.fields')).read_bytes().splitlines() if z and z!=header.strip() and (z.split()[0] in names or b'__wk_btf_'+z.split()[0].hex().encode() in names)};(d/(arm+'.fields')).write_bytes(header+b''.join(z+b'\n' for z in sorted(fields)));out['arms'][arm]=dict(sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest(),type_log=log[-1000:])
 out['changed']=out['arms']['before']['sha256']!=out['arms']['after']['sha256'];out['authority_equal']=(d/'before.fields').read_bytes()==(d/'after.fields').read_bytes();print(x['function'],out['changed'],out['authority_equal'],flush=True);return out
with ThreadPoolExecutor(max_workers=2) as p:out=list(p.map(one,rows))
(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(out).encode()))
