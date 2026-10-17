#!/usr/bin/env python3
"""Compare the same CPU-base selection body in separate native/BPF KVM boots."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['work','out','source-image','target-image','native-image','image-link']:
  p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--libbpf',type=Path,default=Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'))
 a=p.parse_args();b=a.work.resolve();r=a.out.resolve();b.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);source=Path(__file__).resolve().parent;commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,cwd=ROOT);commands.append(dict(label=label,argv=args,rc=q.returncode));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout
 flags=shlex.split(run('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','asmparser']).decode())
 run('fixture-build',['clang++-18',source/'fixture.cpp',ROOT/'tools/ownership/btf_model.cpp','-I'+str(ROOT/'kernel/tools/lib'),*flags,'-std=c++17','-O1','-fexceptions','-l:libbpf.so.1','-lelf','-lz','-o',b/'fixture'])
 run('fixture',[b/'fixture',a.source_image.resolve(),b/'native.bc',b/'fixture.bc',r/'layout.json'])
 run('image-link',[a.image_link.resolve(),b/'fixture.bc',a.source_image.resolve(),a.target_image.resolve(),b/'linked.bc'])
 run('bpf-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',b/'linked.bc','-o',b/'fixture.o'])
 run('native-codegen',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',b/'native.bc','-o',b/'native.o'])
 run('native-execute-build',['clang++-18','-O2','-static','-DNATIVE',source/'execute.cpp',b/'native.o','-o',b/'execute-native'])
 run('bpf-execute-build',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi'),source/'execute.cpp',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',b/'execute-bpf'])
 spec=importlib.util.spec_from_file_location('cpu_root_merge_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');guest=importlib.util.module_from_spec(spec);sys.modules[spec.name]=guest;spec.loader.exec_module(guest);guest.BUILD=b/'guests';guest.RAW=r
 layout=json.loads((r/'layout.json').read_text());outputs={}
 for arm,image in [('native',a.native_image.resolve()),('bpf',a.target_image.resolve().parent/'arch/x86/boot/bzImage')]:
  files=[(b/('execute-'+arm),'execute')];invocation='/execute '+(str(layout['offset'])+' '+str(layout['size'])if arm=='native'else'/fixture.o')
  if arm=='bpf':files.append((b/'fixture.o','fixture.o'))
  data=guest.guest('merge-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+invocation+' > /output/observations.csv 2> /output/stderr\necho $? > /output/rc',files)
  for name,content in data.items():(r/('merge-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(content))
  assert data['rc'].strip()==b'0',(arm,data.get('stderr'))
  outputs[arm]=data['observations.csv']
 assert outputs['native']==outputs['bpf'];count=len(outputs['native'].splitlines())-1;assert count==3136
 for name in ['fixture.bc','linked.bc','native.bc','fixture.o']:(r/(name+'.gz')).write_bytes(gzip.compress((b/name).read_bytes()))
 summary=dict(separate_native_matches=count,bpf_BTF_required=True,source_image_sha256=hashlib.file_digest(a.source_image.open('rb'),'sha256').hexdigest(),target_image_sha256=hashlib.file_digest(a.target_image.open('rb'),'sha256').hexdigest());(r/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
