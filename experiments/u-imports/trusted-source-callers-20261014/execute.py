from pathlib import Path
import subprocess,gzip,json,importlib.util,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-trusted-source-callers-20261014';R=ROOT/'results/u-trusted-source-callers-20261014';S=Path(__file__).resolve().parent
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('execute-native-build',['clang++-18','-O2','-static','-DNATIVE',S/'execute.cpp','-o',B/'execute-native'])
includes=['-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
for name in ['field_authority','field_authority_load']:
 run(name+'-build',['clang-18','-O2',*includes,'-c',ROOT/'tools/componentizer/idioms'/(name+'.c'),'-o',B/(name+'.o')])
run('execute-bpf-build',['clang++-18','-O2','-static',*includes,S/'execute.cpp',B/'field_authority.o',B/'field_authority_load.o','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'execute-bpf'])
spec=importlib.util.spec_from_file_location('u_source_execute_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['native','bpf']:
 files=[(B/('execute-'+arm),'execute')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 if arm=='native':image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage');commands+=['/execute > /output/execution.txt 2>&1','echo EXECUTION_RC=$?']
 else:
  image=ROOT/'.build/p-busybox-open-20261014/image/arch/x86/boot/bzImage';files.extend([(B/'task-after.fields','fields.tsv'),(B/'task-after.o','task.o')]);commands+=['/execute /task.o /fields.tsv > /output/execution.txt 2>&1','echo EXECUTION_RC=$?']
 result=m.guest('execution-'+arm,image,'\n'.join(commands),files)
 for name,data in result.items():(R/('execution-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,'outputs',len(result),flush=True)
