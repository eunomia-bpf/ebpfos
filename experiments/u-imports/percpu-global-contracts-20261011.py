#!/usr/bin/env python3
"""Focused qualified-global replay. WK alone owns whole-image measurement."""
import csv,gzip,hashlib,importlib.util,io,json,os,re,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
B=R/'.build/u-percpu-global-contracts'; RAW=R/'results/u-percpu-global-contracts-20261011'
PREFIX=R/'experiments/u-imports/percpu-global-contracts-20261011'
C=Path('/workspaces/canonical/20261006-2d3e88d9f')
T=R/'.build/u-cpu-bindings-next/tools'
def pack(name,data):
 p=RAW/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def run(label,args,env=None):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env)
 pack(label+'.log',json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 print(label,p.returncode,flush=True);p.check_returncode();return p.stdout

def table(kind,arm,rows):
 path=Path(str(PREFIX)+'-'+kind+'.csv');old=[]
 if path.exists():
  with path.open() as f:old=[r for r in csv.DictReader(f) if r['arm']!=arm]
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(old+rows)

def main():
 arm=sys.argv[1];K=Path(sys.argv[2]).resolve();image=K/'arch/x86/boot/bzImage'
 RAW.mkdir(exist_ok=True);B.mkdir(exist_ok=True);A=B/arm;A.mkdir(exist_ok=True)
 include=['-I',R/'kernel/tools/lib','-I',R/'kernel/tools/include','-I',R/'kernel/tools/include/uapi']
 common=['clang++-18','-O2','-static','-std=c++17',*include]
 libs=[C/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
 source=R/'tests/typed-kernel-memory/percpu_operands.cpp'
 for name,src in [('operands',source),('matrix',R/'tests/typed-kernel-memory/qualified_arguments.cpp'),('primitives',R/'tests/typed-kernel-memory/qualified_primitives.cpp'),('lifetimes',R/'tests/typed-kernel-memory/global_lifetimes.cpp'),('stores',R/'tests/typed-kernel-memory/percpu_global_stores.cpp')]:
  run(arm+'-'+name+'-build',[*common,src,*libs,'-o',A/name]);pack(arm+'/sources/'+src.name,src.read_bytes());pack(arm+'/binaries/'+name,(A/name).read_bytes())
 offset,size=map(int,run(arm+'-describe',[A/'operands','describe',K/'vmlinux']).split())
 run(arm+'-source',['clang-18','-O2','-g','-DCPU_NUMBER_OFFSET='+str(offset),'-emit-llvm','-c',R/'tests/typed-kernel-memory/percpu_operands.c','-o',A/'source.bc'])
 run(arm+'-lower',['opt-18','-load-pass-plugin='+str(T/'kop-bindings.so'),'-load-pass-plugin='+str(T/'assembly.so'),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify',A/'source.bc','-o',A/'lowered.bc'],{**os.environ,'EBPFOS_TYPE_BTF':str(K/'vmlinux')})
 run(arm+'-llc',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',A/'lowered.bc','-o',A/'operands.o'])
 run(arm+'-native-object',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',A/'source.bc','-o',A/'native.o'])
 run(arm+'-native-build',[*common,'-DNATIVE_ORACLE',source,A/'native.o',*libs,'-o',A/'native'])
 s=importlib.util.spec_from_file_location('guest',R/'experiments/u-imports/atomic-retry-20261011.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.BUILD=A;h.RAW=RAW
 commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
 for name,mode in [('matrix','fixed'),('primitives','diagnostic' if arm.startswith('gcc') else 'component'),('lifetimes',''),('stores','')]:
  commands+=f'/bin/busybox mkdir -p /output/{name}\ncd /output/{name}\n/{name} {mode} > control.log 2>&1\necho $? > rc\n'
 commands+=f'cd /output\n/operands /operands.o {offset} {size} > control.log 2>&1\necho $? > rc'
 result=h.guest(arm+'-candidate',image,commands,[(A/n,n) for n in ['matrix','primitives','lifetimes','stores','operands','operands.o']])
 native=h.guest(arm+'-native',C/'image.bzImage',f'/native unused {offset} {size} > /output/control.log 2>&1\necho $? > /output/rc',[(A/'native','native')])
 rows=[]
 for group,count in [('matrix',34),('primitives',15),('lifetimes',6),('stores',6),('operands',16)]:
  prefix='' if group=='operands' else group+'/'
  output=result[prefix+'control.log'].decode();print(group,output,flush=True)
  cases=re.findall(r'(?:OPERAND|ARGUMENT|QUALIFIED) case=(\S+)(?: qualification=\S+)? admitted=(\d+) errno=(\d+) executed=(\d+)',output)
  for name,admitted,error,executed in cases:
   log=result[prefix+name+'.verifier'].decode();pack(arm+'/'+group+'/'+name+'.verifier',log.encode())
   messages='; '.join(line for line in log.splitlines() if any(x in line for x in ['processed ','invalid ','access user','access percpu','safe for any','incompatible address space','qualified pointer','modeled global lifetime','modeled lifetime cannot','Caller passes','pointer store:','type=','is of type','not registered','field authority','cannot write','prohibited','expected to be','not a BTF pointer','permission','authority']))
   rows.append(dict(arm=arm,group=group,case=name,scope='diagnostic: native tags absent' if group=='primitives' and arm.startswith('gcc') else 'required',admitted=int(admitted),errno=int(error),executed=int(executed),message=messages,raw=f'{RAW.relative_to(R)}/{arm}-candidate-outputs.tar.gz'))
  assert len(cases)==count,(group,len(cases));assert result[prefix+'rc'].strip()==b'0',(group,result[prefix+'rc'])
  if group=='lifetimes':assert all(bool(int(a))==n.endswith('untrusted-read') for n,a,e,x in cases)
 table('verdicts',arm,rows)
 assert native['rc'].strip()==b'0',native['control.log']
 actual=list(csv.DictReader(io.StringIO(result['effects.csv'].decode())));oracle=list(csv.DictReader(io.StringIO(native['effects.csv'].decode())))
 assert len(actual)==len(oracle)==3072 and actual==oracle
 assert 'cases=3072 errors=0' in result['control.log'].decode() and 'cases=3072 errors=0' in native['control.log'].decode()
 pack(arm+'/effects.csv',result['effects.csv']);pack(arm+'/native-effects.csv',native['effects.csv'])
 table('differential',arm,[dict(arm=arm,scope='same source GS read; static, global, global-to-global',records_per_arm=3072,cpus=4,differences=0,errors=0,raw=str(RAW.relative_to(R)))])
 paths=[image,K/'vmlinux',K/'.config',C/'image.bzImage',T/'kop-bindings.so',T/'assembly.so',A/'source.bc',A/'lowered.bc',A/'operands.o',A/'native.o',A/'operands',A/'native',A/'matrix',A/'primitives',A/'lifetimes',A/'stores',R/'kernel/kernel/bpf/verifier.c']
 table('identities',arm,[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in paths])
 for p in [A/'source.bc',A/'lowered.bc',A/'operands.o',A/'native.o',A/'native']:pack(arm+'/artifacts/'+p.name,p.read_bytes())
 pack(arm+'/sources/verifier.c',(R/'kernel/kernel/bpf/verifier.c').read_bytes());pack('runner.py',Path(__file__).read_bytes())
 print('FINAL',arm,'cases',len(rows),'admit',sum(r['admitted'] for r in rows),'reject',sum(not r['admitted'] for r in rows),'3072 separate-native matches',flush=True)
if __name__=='__main__':main()
