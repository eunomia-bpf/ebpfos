"""Preserve a private volatile scalar across ordinary bounded callback calls."""
from pathlib import Path
import gzip, importlib.util, json, subprocess, sys
ROOT=Path('/workspaces/repository');HERE=Path(__file__).resolve().parent
B=ROOT/'.build/u-verifier-jumps-20261014';R=ROOT/'results/u-verifier-jumps-20261014'
IMAGE=ROOT/'.build/p-trace-bindings-bulk-20261014/image/arch/x86/boot/bzImage'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stderr.decode()
def build():
 tests=ROOT/'tests/typed-kernel-memory'
 run('fixture-source',['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',HERE/'volatile-scalar.c','-o',B/'fixture-source.bc'])
 run('fixture-entry',['clang-18','-O2','-g','-emit-llvm','-c',tests/'bounded_loop_entry.c','-o',B/'fixture-entry.bc'])
 for arm in ('before','after'):
  log=run('fixture-'+arm+'-lower',['opt-18','-load-pass-plugin='+str(B/(arm+'.so')),'-passes=ebpfos-bounded-loop-callbacks,verify',B/'fixture-source.bc','-o',B/('fixture-'+arm+'-lower.bc')]);print(arm,log,flush=True)
  run('fixture-'+arm+'-link',['llvm-link-18',B/('fixture-'+arm+'-lower.bc'),B/'fixture-entry.bc','-o',B/('fixture-'+arm+'-linked.bc')])
  run('fixture-'+arm+'-private',['opt-18','-passes=internalize,verify','-internalize-public-api-list=bounded_entry,bounded_input,bounded_license',B/('fixture-'+arm+'-linked.bc'),'-o',B/('fixture-'+arm+'.bc')])
  run('fixture-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
 run('fixture-native-codegen',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'fixture-native.o'])
 run('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',tests/'bounded_loop_execute.cpp',B/'fixture-native.o','-o',B/'execute-native'])
 run('fixture-bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),tests/'bounded_loop_execute.cpp',Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'),'-lelf','-lz','-lzstd','-o',B/'execute-bpf'])
def guest(arm):
 spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
 image=IMAGE;commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 if arm=='native':
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'execute-native','execute')];commands+=['/execute original > /output/records 2>&1','echo $? > /output/rc']
 elif arm=='after':
  files=[(B/'execute-bpf','execute'),(B/'fixture-after.o','program.o')];commands+=['/execute /program.o > /output/records 2>&1','echo $? > /output/rc']
 else:
  assert arm=='before';files=[(B/'stats-loader','loader'),(B/'fixture-before.o','program.o')];commands+=['/loader /program.o /output/before > /output/load.log 2>&1']
 outputs=m.guest('fixture-'+arm,image,'\n'.join(commands),files)
 for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,outputs.get('rc',b'').decode().strip(),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='build':build()
 else:guest(sys.argv[1])
