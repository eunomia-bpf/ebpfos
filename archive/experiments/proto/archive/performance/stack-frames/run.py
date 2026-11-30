#!/usr/bin/env python3
"""Read WK's stack failures; measure only those 17 units, never a whole batch."""
import argparse,csv,gzip,json,re,shutil,subprocess,sys
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
import run as wk
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--compiler',type=Path,required=True)
 p.add_argument('--inventory',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);work=a.out/'work';work.mkdir(exist_ok=True)
 with gzip.open(ROOT/'results/wk-20261009T212020Z/per-function.jsonl.gz','rt') as f:
  allrows=[json.loads(l) for l in f]
 failures=[r for r in allrows if 'BPF stack limit is exceeded' in r.get('compiler_message','')]
 wk.packed(a.out/'wk-overflows.json.gz',json.dumps(dict(total=len(allrows),compiled=sum(r['compiled'] for r in allrows),known_overflows=len(failures),rows=failures),indent=2).encode())
 names={r['function'] for r in failures}
 with gzip.open(a.inventory,'rt') as f:inventory=[r for r in csv.DictReader(f,delimiter='\t') if r['function'] in names]
 def invoke(cmd,label):return wk.invoke(cmd,a.out/(label+'.gz'))
 rc,msg=invoke([a.compiler/'units','--input',a.compiler/'prepared/linked.bc','--out',work,'--select',','.join(r['id'] for r in inventory)],'extract')
 if rc:raise RuntimeError(msg)
 rows=[]
 for r in inventory:
  source=work/(r['id']+'.bc')
  actual=subprocess.check_output([ROOT/'.build/proto-core-verifier-size/boundaries',source],text=True)
  if list(csv.DictReader(actual.splitlines(),delimiter='\t'))[0]['function']!=r['function']:raise RuntimeError(actual)
  folder=work/r['id'];folder.mkdir();stage,msg,obj=wk.lower(a.compiler,source,folder,a.out/'lower'/r['id'])
  row=dict(function=r['function'],normal_stage=stage,normal_message=wk.message(msg))
  if stage in ['codegen','compiled']:
   # This enlarges LLVM's EMISSION limit solely to expose the actual frame.
   # It does not alter any verifier limit or transform/hide stack accesses.
   rc,msg=invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-bpf-stack-size=65536','-stack-size-section','-filetype=obj',folder/'types.bc','-o',folder/'diagnostic.o'],'diagnostic-'+r['id'])
   if not rc:
    raw=subprocess.check_output(['llvm-readobj-18','--stack-sizes',folder/'diagnostic.o'],text=True)
    wk.packed(a.out/'sizes'/f'{r["id"]}.txt.gz',raw.encode())
    row['frames']=[dict(function=name,size=int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-fA-F]+)',raw)]
    wk.packed(a.out/'objects'/f'{r["id"]}.o.gz',(folder/'diagnostic.o').read_bytes())
   else:row['diagnostic_error']=wk.message(msg)
  rows.append(row);wk.packed(a.out/'rows.json.gz',json.dumps(rows,indent=2).encode())
  shutil.rmtree(folder);source.unlink();print(json.dumps(row),flush=True)
 (work/'loader').symlink_to((a.compiler/'loader').resolve());(a.out/'kvm').mkdir(exist_ok=True)
 for frame in [512,520,1024]:
  rc,msg=invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-mllvm','-bpf-stack-size=65536','-DFRAME='+str(frame),'-c',HERE/'limit.c','-o',work/'limit.o'],'limit-'+str(frame))
  if rc:raise RuntimeError(msg)
  wk.packed(a.out/'load-objects'/f'{frame}.o.gz',(work/'limit.o').read_bytes())
  rc,msg=invoke(['llvm-readobj-18','--stack-sizes',work/'limit.o'],'limit-size-'+str(frame))
 measured=wk.guest(work,a.out,[512,520,1024],'limits',1)
 for frame,row in measured.items():
  raw=row.pop('verifier_log');row.pop('libbpf_log');row['diagnostic']=wk.verifier_failure(raw)[0] if row['rc'] else ''
 wk.packed(a.out/'stock-limits.json.gz',json.dumps(measured,indent=2).encode());shutil.rmtree(work)
 print(json.dumps(measured,indent=2))
if __name__=='__main__':main()
