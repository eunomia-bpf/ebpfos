"""Replay final name emission on the complete eleven-root lock-binding group."""
from pathlib import Path
import gzip,json,zipfile,re,subprocess,os,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-literal-native-imports-20261014';R=ROOT/'results/u-literal-native-imports-20261014';C=ROOT/'results/wk-cache';P=ROOT/'.build/wk-busybox-open-scope-20261014T125904Z';IMAGE=ROOT/'.build/p-formatted-bindings-20261014/image';RUN='wk-busybox-open-scope-20261014T125904Z'
rows=[json.loads(x)for x in gzip.open(ROOT/'results'/RUN/'per-function.jsonl.gz','rt')];rows=[x for x in rows if x.get('owner')=='U'and x.get('normalized_cause','').startswith('lock_state:')];assert len(rows)==11;wanted={str(x['id']):x for x in rows};found={}
manifest=json.load(gzip.open(C/'manifests'/(RUN+'.json.gz'),'rt'))
for h in manifest['records']:
 with zipfile.ZipFile(C/'records'/h[:2]/(h+'.zip'))as z:
  record=json.loads(z.read('record.json'))
  if record.get('recipe',{}).get('kind')!='lower/types':continue
  log=gzip.decompress(z.read('log.gz'));argv=json.loads(log.splitlines()[0])['argv'];m=re.search(r'/loads/(\d+)/types.bc$',argv[-1])
  if not m or m[1]not in wanted:continue
  i=m[1];d=B/i;d.mkdir(exist_ok=True);unit=record['outputs']['unit'];(d/'before.bc').write_bytes(gzip.decompress((C/'blobs'/unit[:2]/(unit+'.gz')).read_bytes()));found[i]=dict(types_record=h,unit=unit);(R/(i+'-types-recipe.gz')).write_bytes(gzip.compress(log))
assert len(found)==11
sys_path=ROOT/'experiments/wk-whole-kernel';import sys;sys.path.insert(0,str(sys_path));from verdict_protocol import btf_strings
records=[]
def run(i,label,argv):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')});(R/(i+'-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout
for i,x in wanted.items():
 d=B/i;run(i,'final',['opt-18','-load-pass-plugin='+str(B/'after.so'),'-passes=ebpfos-component-subprograms,verify',d/'before.bc','-o',d/'after.bc'])
 for arm in ['before','after']:
  run(i,arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')])
  run(i,arm+'-field',[P/'field-tool','--input',d/(arm+'.bc'),'--btf',IMAGE/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.sites')])
  names=btf_strings((d/(arm+'.o')).read_bytes());header=b'function\tbtf_id\toffset\tsize\n';fields={z for z in(d/(arm+'.source.fields')).read_bytes().splitlines()if z and z!=header.strip()and(z.split()[0]in names or b'__wk_btf_'+z.split()[0].hex().encode()in names)};(d/(arm+'.fields')).write_bytes(header+b''.join(z+b'\n'for z in sorted(fields)))
  for section in ['.text','syscall']:run(i,arm+'-'+section,['llvm-objcopy-18','--dump-section',section+'='+str(d/(arm+section+'.bin')),d/(arm+'.o')])
 equal=all((d/('before'+section+'.bin')).read_bytes()==(d/('after'+section+'.bin')).read_bytes()for section in ['.text','syscall']);authority=(d/'before.fields').read_bytes()==(d/'after.fields').read_bytes();assert equal and authority,x['function']
 before=run(i,'before-ir',['llvm-dis-18',d/'before.bc','-o','-']).decode();after=run(i,'after-ir',['llvm-dis-18',d/'after.bc','-o','-']).decode();imported=re.findall(r'^declare[^\n]*@([^ (]+___ebpfos_compiler)\(',after,re.M);assert imported,x['function'];records.append(dict(id=x['id'],function=x['function'],unit=found[i]['unit'],code_equal=equal,authority_equal=authority,imports=imported,before_sha256=hashlib.sha256((d/'before.o').read_bytes()).hexdigest(),after_sha256=hashlib.sha256((d/'after.o').read_bytes()).hexdigest()));print(x['function'],equal,authority,imported,flush=True)
(R/'selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
