#!/usr/bin/env python3
"""One section-base control; WK alone runs whole-image admission."""
import csv,gzip,hashlib,importlib.util,io,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-percpu-area'
RAW=ROOT/'results/u-percpu-area-20261011'
PREFIX=ROOT/'experiments/u-imports/percpu-area-20261011'
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def write(name,rows,fields):
 with Path(str(PREFIX)+'-'+name+'.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 tag=sys.argv[1] if len(sys.argv)>1 else 'final'
 out=RAW/tag;out.mkdir(parents=True,exist_ok=False)
 spec=importlib.util.spec_from_file_location('area_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BUILD=BUILD;helper.RAW=out
 image=ROOT/'.build/u-percpu-symbols/kernel/arch/x86/boot/bzImage'
 native=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')
 for p in ['tests/typed-kernel-memory/percpu.cpp','tests/typed-kernel-memory/percpu_store_source.c','tests/typed-kernel-memory/percpu_store_execute.cpp',
           'kernel/tools/bpf/resolve_btfids/percpu_layout.c','kernel/tools/bpf/resolve_btfids/percpu_layout.h',
           'kernel/tools/bpf/resolve_btfids/main.c','kernel/scripts/gen-btf.sh','kernel/arch/x86/kernel/vmlinux.lds.S',str(Path(__file__).relative_to(ROOT))]:
  packed(out/'sources'/(p.replace('/','_')+'.gz'),(ROOT/p).read_bytes())
 for p in ['matrix','native','native-source.o','view.c','view']:
  packed(out/(p+'.gz'),(BUILD/p).read_bytes())
 identities=[]
 for label,path in [('candidate_image',image),('candidate_vmlinux',ROOT/'.build/u-percpu-symbols/kernel/vmlinux'),
                   ('native_image',native),('matrix',BUILD/'matrix'),('native_driver',BUILD/'native')]:
  identities.append(dict(label=label,path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()))
 packed(out/'identities.json.gz',json.dumps(identities,indent=2).encode());write('identities',identities,['label','path','sha256'])
 candidate=helper.guest('candidate-'+tag,image,
  '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n'+
  '/matrix > matrix.txt 2>&1\necho $? > matrix.rc\n'+
  '/matrix execute > execution.txt 2>&1\necho $? > execution.rc',[(BUILD/'matrix','matrix')])
 for name,data in candidate.items():packed(out/'candidate'/(name+'.gz'),data)
 print(candidate.get('matrix.txt',b'').decode(),flush=True)
 print('EXECUTION_RC',candidate.get('execution.rc',b'').decode(),flush=True)
 verdicts=[]
 for name,admitted,error in re.findall(r'CPU_CASE name=(\S+) admitted=(\d+) errno=(\d+)',candidate.get('matrix.txt',b'').decode()+candidate.get('execution.txt',b'').decode()):
  log=candidate[name+'.verifier'].decode();message='; '.join(l for l in log.splitlines() if re.search(r'processed |required|missing|cannot|invalid|incompatible|bounds|rdonly|prohibited|unbounded|not a|outside|offset|access beyond|out of bounds',l) and not re.match(r'^\d+:',l))
  verdicts.append(dict(case=name,admitted=int(admitted),errno=int(error),message=message,executed=int(name=='area_execution'),raw=str(out.relative_to(ROOT))+'/candidate/'+name+'.verifier.gz'))
 write('verdicts',verdicts,['case','admitted','errno','message','executed','raw'])
 if candidate.get('matrix.rc',b'').strip()!=b'0' or b'CPU_AREA' not in candidate.get('matrix.txt',b'') or candidate.get('execution.rc',b'').strip()!=b'0':
  raise RuntimeError('candidate failed; retained raw and extracted verdicts')
 oracle=helper.guest('native-'+tag,native,'/native > /output/execution.csv 2> /output/execution.stderr\necho $? > /output/execution.rc',[(BUILD/'native','native')])
 for name,data in oracle.items():packed(out/'native'/(name+'.gz'),data)
 if oracle.get('execution.rc',b'').strip()!=b'0':raise RuntimeError('native failed')
 header="cpu,case,return,errors,object_bytes\n"
 left=list(csv.DictReader(io.StringIO(header+candidate['execution.txt'].decode().split(header,1)[1])))
 right=list(csv.DictReader(io.StringIO(header+oracle['execution.csv'].decode().split(header,1)[1])))
 if len(left)!=1024 or left!=right or any(int(r['errors']) for r in left):raise RuntimeError('differential mismatch')
 write('differential',[dict(cpu=cpu,records=sum(int(r['cpu'])==cpu for r in left),differences=0,scope='typed area/private scalar field vs separate native GS INC32',raw=str(out.relative_to(ROOT))) for cpu in range(4)],['cpu','records','differences','scope','raw'])
 print('AREA_COMPLETE records=1024 differences=0 annotations=0',flush=True)
if __name__=='__main__':main()
