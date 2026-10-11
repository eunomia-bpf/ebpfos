#!/usr/bin/env python3
"""Focused source-address choices; WK alone measures the whole image."""
import csv,gzip,hashlib,importlib.util,io,json,re,sys,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-cpu-read-joins'
RAW=ROOT/'results/u-percpu-read-choices-20261011'
IMAGE=ROOT/'.build/u-percpu-symbols/kernel'
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
PREFIX=ROOT/'experiments/u-imports/percpu-read-choices-20261011'
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def write(name,rows,fields):
 with Path(str(PREFIX)+'-'+name+'.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def messages(log):
 return '; '.join(l for l in log.splitlines() if re.search(
  r'processed |required|missing|cannot|invalid|incompatible|not a|prohibited|bounds|rdonly|expected=|disallowed|infinite loop',l))
def main():
 tag=sys.argv[1] if len(sys.argv)>1 else 'final'
 out=RAW/tag;out.mkdir(parents=True,exist_ok=False)
 spec=importlib.util.spec_from_file_location('read_choice_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 helper.BUILD=BUILD;helper.RAW=out
 for name in ['tools/componentizer/idioms/percpu_effects.h','tools/componentizer/idioms/percpu_address.h',
              'tools/componentizer/idioms/test_percpu_effects.cpp','tools/componentizer/plan/x86_ir_pass.cpp',
              'tools/componentizer/plan/asm_lifter.h','tests/typed-kernel-memory/percpu.cpp',
              'tests/typed-kernel-memory/percpu_store_source.c','tests/typed-kernel-memory/percpu_store_execute.cpp',
              'tests/typed-kernel-memory/percpu_store_storage.c',str(Path(__file__).relative_to(ROOT))]:
  packed(out/'sources'/(name.replace('/','_')+'.gz'),(ROOT/name).read_bytes())
 with tarfile.open(out/'compiler-source-tree.tar.gz','w:gz') as archive:
  archive.add(ROOT/'tools/componentizer',arcname='tools/componentizer',
              filter=lambda entry:None if '__pycache__' in entry.name else entry)
 for p in [*BUILD.glob('*.json'),*BUILD.glob('*.py'),*BUILD.glob('*.ll'),*BUILD.glob('*.bc'),
           *BUILD.glob('*.o'),*BUILD.glob('*.fields'),*BUILD.glob('*.sites'),*BUILD.glob('*.tar.gz'),
           *BUILD.glob('source/*'),*BUILD.glob('prepared-*/*'),*BUILD.glob('compile-*/*.bc'),
           BUILD/'matrix',BUILD/'bpf',BUILD/'native',BUILD/'loader',BUILD/'tools/assembly.so',BUILD/'tools/kop-bindings.so',
           *BUILD.glob('diagnostics/*'),*BUILD.glob('compile-logs-*/*.gz'),*BUILD.glob('baseline-logs-*/*.gz')]:
  if p.is_file():
   name=str(p.relative_to(BUILD)).replace('/','_')
   if p.suffix=='.gz':(out/name).write_bytes(p.read_bytes())
   else:packed(out/(name+'.gz'),p.read_bytes())
 identities={}
 for name,p in [('candidate_image',IMAGE/'arch/x86/boot/bzImage'),('candidate_vmlinux',IMAGE/'vmlinux'),
                ('candidate_config',IMAGE/'.config'),('native_image',CANONICAL/'image.bzImage'),
                ('canonical_ir',CANONICAL/'linked-ir.bc'),('baseline_assembly',ROOT/'.build/u-gs-logical/tools/assembly.so'),
                ('baseline_bindings',ROOT/'.build/u-gs-logical/tools/kop-bindings.so'),
                ('candidate_assembly',BUILD/'tools/assembly.so'),('candidate_bindings',BUILD/'tools/kop-bindings.so'),
                ('driver',BUILD/'driver'),('loader',BUILD/'loader')]:
  identities[name]=dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
 packed(out/'identities.json.gz',json.dumps(identities,indent=2).encode())
 write('identities',[dict(label=n,**v) for n,v in identities.items()],['label','path','sha256'])
 outputs=helper.guest('candidate-'+tag,IMAGE/'arch/x86/boot/bzImage',
  '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n'+
  '/matrix > matrix.txt 2>&1\necho $? > matrix.rc\n'+
  '/bpf /source.o /source.fields > execution.csv 2> execution.stderr\necho $? > execution.rc\n'+
  '\n'.join('/loader /'+n+'.o /output/'+n+' /'+n+'.fields > /output/'+n+'.libbpf 2>&1' for n in ('1245','1248')),
  [(BUILD/p,p) for p in ['matrix','bpf','source.o','source.fields','loader','1245.o','1245.fields','1248.o','1248.fields']])
 for name,data in outputs.items():packed(out/'candidate'/(name+'.gz'),data)
 print(outputs.get('matrix.txt',b'').decode(),flush=True)
 print(outputs.get('execution.stderr',b'').decode()[-1800:],flush=True)
 for name in ('1245','1248'):print(name,outputs.get(name+'.json',b'').decode(),flush=True)
 if outputs.get('matrix.rc',b'').strip()!=b'0' or outputs.get('execution.rc',b'').strip()!=b'0':
  raise RuntimeError('candidate failed; retained raw')
 native=helper.guest('native-'+tag,CANONICAL/'image.bzImage',
  '/native > /output/execution.csv 2> /output/execution.stderr\necho $? > /output/execution.rc',[(BUILD/'native','native')])
 for name,data in native.items():packed(out/'native'/(name+'.gz'),data)
 if native.get('execution.rc',b'').strip()!=b'0':raise RuntimeError('native failed; retained raw')
 left=list(csv.DictReader(io.StringIO(outputs['execution.csv'].decode())))
 right=list(csv.DictReader(io.StringIO(native['execution.csv'].decode())))
 if len(left)!=1024 or left!=right or any(int(r['errors']) for r in left):
  raise RuntimeError('differential mismatch; retained raw')
 write('differential',[dict(cpu=cpu,records=sum(int(r['cpu'])==cpu for r in left),differences=0,raw=str(out.relative_to(ROOT))) for cpu in range(4)],
       ['cpu','records','differences','raw'])
 verdicts=[]
 for name,admitted,error in re.findall(r'CPU_CASE name=(\S+) admitted=(\d+) errno=(\d+)',outputs['matrix.txt'].decode()):
  log=outputs[name+'.verifier'].decode();message=messages(log)
  verdicts.append(dict(case=name,admitted=int(admitted),errno=int(error),message=message,executed=0,raw=str(out.relative_to(ROOT))+'/candidate/'+name+'.verifier.gz'))
 write('verdicts',verdicts,['case','admitted','errno','message','executed','raw'])
 selected=[]
 for label,file in [('baseline','baseline.json'),('candidate','selected.json')]:
  for r in json.loads((BUILD/file).read_text()):
   number={'__cyc2ns_read':'1245','native_sched_clock':'1248'}.get(r['function'])
   r.update(arm=label,admitted='unmeasured',raw=str(out.relative_to(ROOT)))
   if label=='candidate':
    if number:
     v=json.loads(outputs[number+'.json']);r['admitted']=int(v['rc']==0) if v['stage']!='open' else 'unmeasured';r['diagnostic']=json.dumps(v,sort_keys=True)
     if number+'.verifier' in outputs:r['diagnostic']+='; '+messages(outputs[number+'.verifier'].decode())
    else:r['admitted']=1;r['diagnostic']='independent source global; 1024 separately matched records'
   selected.append(r)
 write('selected',selected,['arm','function','stage','diagnostic','admitted','raw'])
 host=(BUILD/'diagnostics/host-final2.log').read_text()
 write('host',[dict(bits=bits,mode=mode,lowered=lowered,scope='host LLVM diagnostic') for bits,mode,lowered in
       re.findall(r'CPU_READ_CHOICE bits=(\d+) mode=(\d+) lowered=(\d+)',host)],['bits','mode','lowered','scope'])
 print('READ_CHOICE_COMPLETE records=1024 differences=0 annotations=0',flush=True)
if __name__=='__main__':main()
