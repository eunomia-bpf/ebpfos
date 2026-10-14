from pathlib import Path
import subprocess,gzip,json,importlib.util,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';S=Path(__file__).resolve().parent
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('native-build',['clang++-18','-static','-O2','-DNATIVE',S/'execute.cpp','-o',B/'execute-native'])
includes=['-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
for name in ['field_authority','field_authority_load']:
 run(name+'-build',['clang-18','-O2',*includes,'-c',ROOT/'tools/componentizer/idioms'/(name+'.c'),'-o',B/(name+'.o')])
run('bpf-build',['clang++-18','-static','-O2',*includes,S/'execute.cpp',B/'field_authority.o',B/'field_authority_load.o','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'execute-bpf'])
spec=importlib.util.spec_from_file_location('u_nullable_execute_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['native','bpf']:
 files=[(B/('execute-'+arm),'execute')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 if arm=='native':image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage');commands+=['/execute > /output/execution.txt 2>&1','echo EXECUTION_RC=$?']
 else:
  image=B/'image-fixed/arch/x86/boot/bzImage'
  for label in ['fixture-before','fixture-after','scalar-after']:files.extend([(B/(label+'.o'),label+'.o'),(B/(label+'.fields'),label+'.fields')])
  for label,out in [('fixture-before','before'),('scalar-after','scalar'),('fixture-after','execution')]:
   load_only=' --load-only' if out!='execution' else ''
   commands+=['/execute /'+label+'.o /'+label+'.fields'+load_only+' > /output/'+out+'.txt 2>&1','echo '+out.upper()+'_RC=$?']
   if out!='execution':commands+=['/bin/busybox cp /output/execution.verifier /output/'+out+'.verifier']
 result=m.guest('execution-'+arm,image,'\n'.join(commands),files)
 for name,data in result.items():(R/('execution-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,'outputs',len(result),flush=True)
