#!/usr/bin/env python3
"""Build and execute the pointer-load/field-write control in separate KVM boots."""
from pathlib import Path
import argparse,gzip,json,subprocess,shlex,importlib.util,sys,os
ROOT=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['work','out','before','after','image','native-image']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--bindings',type=Path)
 p.add_argument('--unguarded-contract',action='store_true')
 p.add_argument('--libbpf',type=Path,default=Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'));a=p.parse_args();b=a.work.resolve();r=a.out.resolve();b.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);source=Path(__file__).resolve().parent;commands=[];extra=['-DUNGUARDED_CONTRACT','-DFORCE_VALID']if a.unguarded_contract else[];env={k:v for k,v in os.environ.items()if not k.startswith(('EBPFOS_','P_X86_'))};env['EBPFOS_TYPE_BTF']=str(a.image.resolve())
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,cwd=ROOT,env=env,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(r/(label+'.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout
 flags=shlex.split(run('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter']).decode());run('describe-build',['clang++-18',source/'describe.cpp','-I'+str(ROOT/'kernel/tools/lib'),*flags,'-std=c++17','-O1','-l:libbpf.so.1','-lelf','-lz','-o',b/'describe'])
 run('source',['clang-18','-O1','-g',*extra,'-target','bpf','-fno-optimize-sibling-calls','-emit-llvm','-c',source/'values.c','-o',b/'source.bc']);run('describe',[b/'describe',b/'source.bc',a.image.resolve(),b/'input.bc',*([a.bindings.resolve()]if a.bindings else[])])
 for arm,plugin in [('before',a.before),('after',a.after)]:
  run(arm+'-subprograms',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',b/'input.bc','-o',b/(arm+'.bc')]);run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',b/(arm+'.bc'),'-o',b/(arm+'.o')])
 run('native-source',['clang-18','-O1',*extra,'-DNATIVE','-c',source/'values.c','-o',b/'native.o']);run('native-executor',['clang++-18','-O2','-static',*extra,'-DNATIVE',source/'execute.cpp',b/'native.o','-o',b/'execute-native']);run('bpf-executor',['clang++-18','-O2','-static',*extra,'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi'),source/'execute.cpp',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',b/'execute-bpf'])
 spec=importlib.util.spec_from_file_location('loaded_storage_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');guest=importlib.util.module_from_spec(spec);sys.modules[spec.name]=guest;spec.loader.exec_module(guest);guest.BUILD=b/'guests';guest.RAW=r;outputs={}
 for arm,image in [('native',a.native_image.resolve()),('bpf',a.image.resolve().parent/'arch/x86/boot/bzImage')]:
  files=[(b/('execute-'+arm),'execute')];command='/execute'
  if arm=='bpf':files.append((b/'after.o','after.o'));command+=' /after.o'
  data=guest.guest('values-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+command+' > /output/values.csv 2> /output/stderr\necho $? > /output/rc',files)
  for name,content in data.items():(r/(arm+'-'+name+'.gz')).write_bytes(gzip.compress(content))
  assert data['rc'].strip()==b'0',(arm,data.get('stderr'));outputs[arm]=data['values.csv']
 assert outputs['native']==outputs['bpf'];count=len(outputs['native'].splitlines())-1;assert count==2048
 (r/'summary.json').write_text(json.dumps(dict(separate_native_matches=count,NULL_inputs=0 if a.unguarded_contract else 1024,nonNULL_inputs=2048 if a.unguarded_contract else 1024,explicit_check_workload=a.unguarded_contract,complete_field_and_guard_comparisons=True,BTF_required=True),indent=2)+'\n');print('separate-native matches',count,flush=True)
if __name__=='__main__':main()
