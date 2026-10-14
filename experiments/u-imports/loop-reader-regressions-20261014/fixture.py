import subprocess,gzip,json,os,sys,importlib.util
from pathlib import Path
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-loop-regressions-20261014';R=ROOT/'results/u-loop-regressions-20261014';P=ROOT/'.build/wk-whole-kernel/20261013T221458Z';identity=json.load(gzip.open(ROOT/'results/wk-20261013T221458Z/identity.json.gz','rt'))
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=identity['kernel_build']+'/vmlinux'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('fixture-extract',['llvm-extract-18','--recursive','--func=find_next_clump8',ROOT/'.build/u-core-loop-progress/find_next_clump8/memory-lowering.bc','-o',B/'fixture-original.bc'])
run('fixture-entry',['clang-18','-target','bpf','-ffreestanding','-fshort-wchar','-O2','-g','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/periodic_bitmap_entry.c','-o',B/'fixture-entry.bc'])
run('fixture-link',['llvm-link-18',B/'fixture-original.bc',B/'fixture-entry.bc','-o',B/'fixture-source.bc'])
for arm,loop in [('before',ROOT/'.build/u-sequential-loop-group/after.so'),('after',B/'after.so')]:
 current=B/'fixture-source.bc'
 for stage,plugins,passes in identity['lowering_stages'][4:6]:
  output=B/('fixture-'+arm+'-'+stage+'.bc');run('fixture-'+arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(loop if x=='loop-counts' else P/(x+'.so')) for x in plugins],'-passes='+passes,current,'-o',output]);current=output
 run('fixture-'+arm+'-internal',['opt-18','-passes=internalize,verify','-internalize-public-api-list=periodic_bitmap_entry,periodic_bitmap_input',current,'-o',B/('fixture-'+arm+'.bc')])
 run('fixture-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
run('fixture-native-source',['clang-18','-O2','-c',B/'fixture-original.bc','-o',B/'fixture-native.o'])
run('fixture-native-entry',['clang-18','-O2','-c',ROOT/'tests/typed-kernel-memory/periodic_bitmap_entry.c','-o',B/'fixture-native-entry.o'])
run('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',ROOT/'tests/typed-kernel-memory/periodic_bitmap_execute.cpp',B/'fixture-native.o',B/'fixture-native-entry.o','-o',B/'native'])
run('fixture-bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),ROOT/'tests/typed-kernel-memory/periodic_bitmap_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
spec=importlib.util.spec_from_file_location('u_periodic_fixture_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['before','after','native']:
 native=arm=='native';files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files.append((B/('fixture-'+arm+'.o'),'fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else Path(identity['kernel_build'])/'arch/x86/boot/bzImage'
 result=m.guest('fixture-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
 for n,data in result.items():(R/('fixture-'+arm+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print('fixture',arm,result.get('rc'),result.get('records',b'')[-180:],flush=True)
