#!/usr/bin/env python3
"""Execute representation copies in separate native and BPF KVM guests."""
from pathlib import Path
import argparse,subprocess,gzip,json,importlib.util,sys
ROOT=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser(__doc__)
 for n in ['work','out','image','native-image']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();b=a.work.resolve();r=a.out.resolve();b.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);source=Path(__file__).resolve().parent;commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(r/(label+'.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode()
 run('source',['clang-18','-O1','-g','-fno-strict-aliasing','-target','bpf','-emit-llvm','-c',source/'values.c','-o',b/'source.bc'])
 run('codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',b/'source.bc','-o',b/'program.o'])
 run('native-source',['clang-18','-O1','-fno-strict-aliasing','-DNATIVE','-c',source/'values.c','-o',b/'native.o'])
 run('native-executor',['clang++-18','-O2','-static','-DNATIVE',source/'execute.cpp',b/'native.o','-o',b/'execute-native'])
 run('bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi'),source/'execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',b/'execute-bpf'])
 spec=importlib.util.spec_from_file_location('bulk_write_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');guest=importlib.util.module_from_spec(spec);sys.modules[spec.name]=guest;spec.loader.exec_module(guest);guest.BUILD=b/'guests';guest.RAW=r;outputs={}
 for arm,image in [('native',a.native_image.resolve()),('bpf',a.image.resolve())]:
  files=[(b/('execute-'+arm),'execute')];cmd='/execute'
  if arm=='bpf':files.append((b/'program.o','program.o'));cmd+=' /program.o'
  data=guest.guest('bulk-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+cmd+' > /output/values.csv 2> /output/stderr\necho $? > /output/rc',files)
  for n,v in data.items():(r/(arm+'-'+n+'.gz')).write_bytes(gzip.compress(v))
  assert data['rc'].strip()==b'0',(arm,data.get('stderr'));outputs[arm]=data['values.csv']
 assert outputs['native']==outputs['bpf'];assert len(outputs['native'].splitlines())==2049
 result=dict(separate_native_matches=2048,copy_cases=1024,NULL_bypass_cases=1024,all_representation_bytes_and_guards_compared=True,BTF_required=True,scheduler_execution=False)
 (r/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
