from pathlib import Path
import gzip,json,subprocess,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-affine-read-states-20261014';R=ROOT/'results/u-affine-read-states-20261014'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('fixture-source',['clang-18','-target','x86_64-unknown-linux-gnu','-ffreestanding','-fshort-wchar','-ffinite-loops','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/affine_state_entry.c','-o',B/'fixture-source.bc'])

run('fixture-native',['clang++-18','-O2','-static','-DNATIVE','-ffinite-loops',ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp','-x','c',ROOT/'tests/typed-kernel-memory/affine_state_entry.c','-o',B/'native'])
run('fixture-bpf',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp',ROOT/'.build/p-binding-target-bulk-20261014/image/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
run('fixture-original-definitions',['llvm-extract-18','--func=bpf_iter_num_new','--func=bpf_iter_num_next','--func=bpf_iter_num_destroy',B/'13789/refine.bc','-o',B/'iterator-originals.bc'])
run('fixture-retain-originals',['llvm-link-18',B/'fixture-source.bc',B/'iterator-originals.bc','-o',B/'fixture-collision.bc'])
for arm in ['before','after']:
 run('fixture-'+arm+'-lower',['opt-18','-load-pass-plugin='+str(ROOT/'.build/u-current-loops-20261014/after.so' if arm=='before' else B/'after.so'),'-passes=ebpfos-bounded-loop-callbacks,verify',B/'fixture-collision.bc','-o',B/('fixture-'+arm+'-lower.bc')])
 run('fixture-'+arm+'-internal',['opt-18','-passes=internalize,verify','-internalize-public-api-list=returned_object_entry,writer_input,writer_record,reader_table',B/('fixture-'+arm+'-lower.bc'),'-o',B/('fixture-'+arm+'.bc')])
 run('fixture-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
spec=importlib.util.spec_from_file_location('u_finite_reader_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['before','after','native']:
 native=arm=='native';files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files.append((B/('fixture-'+arm+'.o'),'fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else ROOT/'.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage'
 result=m.guest('fixture-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
 for n,data in result.items():(R/('fixture-'+arm+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print(arm,result.get('rc'),result.get('records',b'')[-150:],flush=True)
