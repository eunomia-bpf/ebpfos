from pathlib import Path
import gzip,json,subprocess,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-finite-readers-20261014';R=ROOT/'results/u-finite-readers-20261014'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
run('fixture-reader-build',['clang++-18','-O1','-I'+str(B/'source/tools/componentizer/idioms'),'-Ikernel/tools/lib',ROOT/'tools/componentizer/idioms/test_finite_read_calls.cpp','-o',B/'test_finite_read_calls',*flags,'-l:libbpf.so.1'])
run('fixture-source',['clang-18','-target','bpf','-ffreestanding','-ffinite-loops','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/finite_reader_entry.c','-o',B/'fixture-source.bc'])
run('fixture-readers',[B/'test_finite_read_calls',B/'fixture-source.bc',B/'fixture-readers.bc','reader_scan'])
run('fixture-native',['clang++-18','-O2','-static','-DNATIVE','-ffinite-loops',ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp','-x','c',ROOT/'tests/typed-kernel-memory/finite_reader_entry.c','-o',B/'native'])
run('fixture-bpf',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp',ROOT/'.build/p-native-source-prototypes-20261013/image/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
for arm in ['before','after']:
 run('fixture-'+arm+'-lower',['opt-18','-load-pass-plugin='+str(B/(arm+'.so')),'-passes=ebpfos-bounded-loop-callbacks,verify',B/'fixture-readers.bc','-o',B/('fixture-'+arm+'-lower.bc')])
 run('fixture-'+arm+'-internal',['opt-18','-passes=internalize,verify','-internalize-public-api-list=returned_object_entry,writer_input,writer_record,reader_table',B/('fixture-'+arm+'-lower.bc'),'-o',B/('fixture-'+arm+'.bc')])
 run('fixture-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
spec=importlib.util.spec_from_file_location('u_finite_reader_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['before','after','native']:
 native=arm=='native';files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files.append((B/('fixture-'+arm+'.o'),'fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage'
 result=m.guest('fixture-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
 for n,data in result.items():(R/('fixture-'+arm+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print(arm,result.get('rc'),result.get('records',b'')[-150:],flush=True)
