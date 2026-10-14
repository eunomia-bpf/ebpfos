"""Run the scalar storage representative on separate L1 and native guests."""
from pathlib import Path
import gzip,json,subprocess,importlib.util,sys,os
ROOT=Path(__file__).resolve().parents[3]
B=ROOT/'.build/u-scalar-storage-authority-20261014';R=ROOT/'results/u-scalar-storage-authority-20261014'
S=Path(__file__).resolve().parent;P=ROOT/'.build/wk-busybox-open-scope-20261014T163005Z'
IMAGE=ROOT/'.build/p-trace-bindings-bulk-20261014/image'
def run(label,args):
    args=list(map(str,args));p=subprocess.run(args,capture_output=True)
    (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
    p.check_returncode();return p.stdout
if sys.argv[1]=='build':
    run('effects-source',['clang-18','-O1','-g','-emit-llvm','-c',S/'effects.c','-o',B/'effects-source.bc'])
    run('effects-lower',['opt-18','-load-pass-plugin='+str(ROOT/'.build/u-native-trust-contracts-20261014/assembly.so'),
        '-passes=p-x86-lower,verify',B/'effects-source.bc','-o',B/'effects.bc'])
    run('effects-inline',['opt-18','-passes=always-inline,globaldce,verify',B/'effects.bc','-o',B/'effects-inline.bc'])
    run('effects-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'effects-inline.bc','-o',B/'effects.o'])
    run('effects-fields',[B/'field-tool','--input',B/'effects-source.bc','--btf',IMAGE/'vmlinux',
        '--table',B/'effects.scalar','--load-table',B/'effects.fields','--report',B/'effects.sites'])
    run('effects-native-object',['clang-18','-O1','-DNATIVE','-c',S/'effects.c','-o',B/'effects-native.o'])
    run('effects-native-executor',['clang++-18','-O2','-static','-DNATIVE',S/'execute.cpp',B/'effects-native.o','-o',B/'execute-native'])
    run('effects-bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(ROOT/'kernel/tools/include/uapi'),S/'execute.cpp',P/'field_authority.o',P/'field_authority_load.o',
        '/var/tmp/sc-native-inline-cr4-20261012/image/tools/bpf/resolve_btfids/libbpf/libbpf.a',
        '-lelf','-lz','-lzstd','-o',B/'execute-bpf'])
    source=run('effects-source-ir',['llvm-dis-18',B/'effects-source.bc','-o','-']).decode()
    lowered=run('effects-lowered-ir',['llvm-dis-18',B/'effects.bc','-o','-']).decode()
    assert 'llvm.memset.p0.i64' in source and 'i64 16' in source
    assert 'atomicrmw volatile or' in lowered and 'store i8' in lowered
    sys.exit(0)
arm=sys.argv[1];assert arm in ['bpf','native']
spec=importlib.util.spec_from_file_location('u_scalar_effects_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
m.BUILD=B/'guests';m.RAW=R
files=[(B/('execute-'+arm),'execute')]
commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
if arm=='bpf':
    image=IMAGE/'arch/x86/boot/bzImage';files.extend([(B/'effects.o','effects.o'),(B/'effects.fields','effects.fields')])
    invoke='/execute /effects.o /effects.fields'
else:
    image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';invoke='/execute'
commands += [invoke+' > /output/records 2> /output/records.stderr','echo $? > /output/rc']
outputs=m.guest('effects-'+arm,image,'\n'.join(commands),files)
for name,data in outputs.items():(R/('effects-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(arm,outputs.get('rc',b'').decode().strip(),outputs.get('records',b'').decode()[-100:])
