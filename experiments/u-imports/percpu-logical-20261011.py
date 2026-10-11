#!/usr/bin/env python3
"""Reuse the GS instruction-family control; only two canonical bodies are touched."""
import csv,gzip,hashlib,importlib.util,io,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-gs-logical'
RAW=ROOT/'results/u-percpu-logical-20261011'
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 tag=sys.argv[1] if len(sys.argv)>1 else 'final'
 spec=importlib.util.spec_from_file_location('gs_control',ROOT/'experiments/u-imports/percpu-arithmetic-20261011.py')
 control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
 control.BUILD=BUILD;control.RAW=RAW
 control.main()
 out=RAW/tag
 for p in [Path(__file__),ROOT/'tools/componentizer/whole_kernel/batch_driver.cpp',
           BUILD/'driver',BUILD/'driver-build.log',BUILD/'driver-build-command.json',
           BUILD/'build-all-2.log',BUILD/'host.log',BUILD/'host-final.log',BUILD/'host-final-2.log',BUILD/'baseline.json']:
  if p.exists():packed(out/'additional'/(p.name+'.gz'),p.read_bytes())
 for p in (BUILD/'host-final-2').glob('*'):
  if p.is_file():packed(out/'host-final-2'/(p.name+'.gz'),p.read_bytes())
 for number in ('3018','6373'):
  for suffix in ('.o','.fields','.sites','.ll'):
   p=BUILD/(number+suffix)
   if p.exists():packed(out/'selected-artifacts'/(p.name+'.gz'),p.read_bytes())
 # Admission of complete canonical bodies is attempted only when the compiler
 # produced them; unresolved external calls remain visible to libbpf.
 spec=importlib.util.spec_from_file_location('gs_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 guest=importlib.util.module_from_spec(spec);spec.loader.exec_module(guest)
 guest.BUILD=BUILD;guest.RAW=out
 files=[(BUILD/'loader','loader')];names=[]
 for number in ('3018','6373'):
  if not (BUILD/(number+'.o')).exists():continue
  names.append(number)
  for suffix in ('.o','.fields'):files.append((BUILD/(number+suffix),number+suffix))
 if names:
  outputs=guest.guest('selected-'+tag,control.IMAGE/'arch/x86/boot/bzImage',
   '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+
   '\n'.join('/loader /'+n+'.o /output/'+n+' /'+n+'.fields > /output/'+n+'.libbpf 2>&1' for n in names),files)
  for name,data in outputs.items():packed(out/'selected-outputs'/(name+'.gz'),data)
  for n in names:print(n,outputs.get(n+'.json',b'missing verdict').decode(),flush=True)
 archive(tag)
 extract(tag)
def archive(tag):
 out=RAW/tag
 for name in ('baseline.json','driver-build-command.json','driver-build.log'):
  p=BUILD/name
  if p.exists():packed(out/'additional'/(name+'.gz'),p.read_bytes())
 packed(out/'additional/batch_driver.cpp.gz',(ROOT/'tools/componentizer/whole_kernel/batch_driver.cpp').read_bytes())
 packed(out/'additional/control.py.gz',Path(__file__).read_bytes())
 data=json.loads(gzip.decompress((out/'identity.json.gz').read_bytes()))
 data['candidate_vmlinux_elf']=data.pop('candidate_btf',data.get('candidate_vmlinux_elf'))
 for name,p in [('current_bindings',BUILD/'tools/kop-bindings.so'),
                ('baseline_bindings',ROOT/'.build/u-gs-arithmetic/tools/kop-bindings.so'),('driver',BUILD/'driver')]:
  data[name]=dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
 packed(out/'identity.json.gz',json.dumps(data,indent=2).encode())
def extract(tag):
 out=RAW/tag;prefix=ROOT/'experiments/u-imports/percpu-logical-20261011'
 def write(suffix,rows,fields):
  with Path(str(prefix)+'-'+suffix+'.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 text=gzip.decompress((out/'candidate/matrix.txt.gz').read_bytes()).decode()
 rows=[]
 for name,admitted,error in re.findall(r'ARITH_CASE name=(\S+) admitted=(\d+) errno=(\d+)',text):
  log=gzip.decompress((out/'candidate'/(name+'.verifier.gz')).read_bytes()).decode()
  lines=log.splitlines();message='; '.join(x for x in lines if ('processed ' in x or re.search(r'required|missing|cannot|invalid|incompatible|not a|prohibited|bounds|rdonly|expected=|disallowed|access beyond',x)))
  rows.append(dict(case=name,admitted=int(admitted),errno=int(error),message=message,executed=0,raw=str(out.relative_to(ROOT))+'/candidate/'+name+'.verifier.gz'))
 write('verdicts',rows,['case','admitted','errno','message','executed','raw'])
 left=list(csv.DictReader(io.StringIO(gzip.decompress((out/'candidate/execution.csv.gz').read_bytes()).decode())))
 right=list(csv.DictReader(io.StringIO(gzip.decompress((out/'native/execution.csv.gz').read_bytes()).decode())))
 write('differential',[dict(cpu=cpu,records=sum(int(x['cpu'])==cpu for x in left),differences=sum(x!=y for x,y in zip(left,right) if int(x['cpu'])==cpu),raw=str(out.relative_to(ROOT))) for cpu in range(4)],['cpu','records','differences','raw'])
 write('host',json.loads((BUILD/'host-final-2/summary.json').read_text()),['case','source_sites','operations','expected','llvm_verified'])
 identity=json.loads(gzip.decompress((out/'identity.json.gz').read_bytes()))
 write('identities',[dict(label=k,**v) for k,v in identity.items()],['label','path','sha256'])
 selected=json.loads((BUILD/'selected.json').read_text())
 for row in selected:
  row['raw']=str(out.relative_to(ROOT));row['admitted']='unmeasured'
  number={'raise_ktimers_thread':'3018','hrtimer_run_queues':'6373'}.get(row['function'])
  path=out/'selected-outputs'/(str(number)+'.json.gz')
  if number and path.exists():
   verdict=json.loads(gzip.decompress(path.read_bytes()))
   row['admitted']='unmeasured' if verdict['stage']=='open' else int(verdict['rc']==0)
   libbpf=gzip.decompress((out/'selected-outputs'/(number+'.libbpf.gz')).read_bytes()).decode()
   row['diagnostic']=json.dumps(verdict,sort_keys=True)+'; '+libbpf.splitlines()[-1]
  elif row['function']=='store_test':row['admitted']=1;row['diagnostic']='independent global checked; executed in source differential'
 write('selected',selected,['function','stage','diagnostic','raw','admitted'])
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--extract':archive(sys.argv[2]);extract(sys.argv[2])
 else:main()
