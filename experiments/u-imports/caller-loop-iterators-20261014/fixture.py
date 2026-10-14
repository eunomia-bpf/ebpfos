import subprocess,gzip,json,os,sys,importlib.util
from pathlib import Path
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-caller-iterators-20261014';R=ROOT/'results/u-caller-iterators-20261014';P=ROOT/'.build/wk-whole-kernel/20261013T221458Z'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('fixture-source',['clang-18','-target','bpf','-ffreestanding','-DSTEP_PACKET_NESTED','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/step_packet_entry.c','-o',B/'fixture-source.bc'])
run('fixture-native',['clang++-18','-O2','-static','-DNATIVE','-DSTEP_PACKET_NESTED',ROOT/'tests/typed-kernel-memory/step_packet_execute.cpp','-x','c',ROOT/'tests/typed-kernel-memory/step_packet_entry.c','-o',B/'native'])
run('fixture-bpf',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),ROOT/'tests/typed-kernel-memory/step_packet_execute.cpp',str(ROOT/'.build/p-native-source-prototypes-20261013/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'),'-lelf','-lz','-lzstd','-o',B/'bpf'])
for arm,loop in [('before',ROOT/'.build/u-step-packets-20261014/after.so'),('after',B/'after.so')]:
 passes=('ebpfos-source-loop-iterators,' if arm=='after' else '')+'ebpfos-scalar-arg-packets,ebpfos-bounded-loop-callbacks,verify'
 run('fixture-'+arm+'-lower',['opt-18','-load-pass-plugin='+str(P/'arg-packets.so'),'-load-pass-plugin='+str(loop),'-passes='+passes,B/'fixture-source.bc','-o',B/('fixture-'+arm+'-lower.bc')])
 run('fixture-'+arm+'-internal',['opt-18','-passes=internalize,verify','-internalize-public-api-list=step_packet_entry,step_packet_input,packet_calls',B/('fixture-'+arm+'-lower.bc'),'-o',B/('fixture-'+arm+'.bc')])
 run('fixture-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
spec=importlib.util.spec_from_file_location('u_step_packet_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['before','after','native']:
 native=arm=='native';files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files.append((B/('fixture-'+arm+'.o'),'fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage'
 result=m.guest('fixture-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
 for n,data in result.items():(R/('fixture-'+arm+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print(arm,result.get('rc'),result.get('records',b'')[-220:],flush=True)
