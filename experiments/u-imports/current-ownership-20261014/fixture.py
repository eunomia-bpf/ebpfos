"""Aggregate source pointer proof, conditional consumer, separate native oracle."""
from pathlib import Path
import gzip, importlib.util, json, os, subprocess, sys
ROOT=Path('/workspaces/repository'); B=ROOT/'.build/u-current-ownership-20261014'; R=ROOT/'results/u-current-ownership-20261014'
OLD=ROOT/'.build/u-guarded-object-inputs-20261014'; P=ROOT/'.build/wk-busybox-open-scope-20261014T163005Z'; IMAGE=ROOT/'.build/p-trace-bindings-bulk-20261014/image'
TOOLS=ROOT/'.build/u-boundary-nullability-20261014'
def run(label,args):
    args=list(map(str,args));p=subprocess.run(args,env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')},capture_output=True)
    (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
if sys.argv[1]=='build':
    run('fixture-source',[TOOLS/'fixture',ROOT/'.build/u-embedded-native-arguments-20261014/fixture-source.bc',TOOLS/'fixture-source.bc',IMAGE/'vmlinux',B/'fixture-source.bc'])
    run('fixture-source-contracts',['opt-18','-load-pass-plugin='+str(TOOLS/'types.so'),'-passes=ebpfos-closed-image-nonnull,verify',B/'fixture-source.bc','-o',B/'fixture-marked.bc'])
    for arm,source,plugin in [('before',B/'fixture-source.bc',TOOLS/'before.so'),('after',B/'fixture-marked.bc',TOOLS/'types.so')]:
        run('fixture-'+arm+'-inline',[TOOLS/'inline',source,B/('fixture-'+arm+'-inline.bc')])
        run('fixture-'+arm+'-types',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-object-types,verify',B/('fixture-'+arm+'-inline.bc'),'-o',B/('fixture-'+arm+'.bc')])
        run('fixture-'+arm+'-body',['llvm-diff-18',B/'fixture-source.bc',B/('fixture-'+arm+'.bc'),'guarded_owner'])
        run('fixture-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
        run('fixture-'+arm+'-fields',[P/'field-tool','--input',B/('fixture-'+arm+'.bc'),'--btf',IMAGE/'vmlinux','--table',B/('fixture-'+arm+'.scalar'),'--load-table',B/('fixture-'+arm+'.fields'),'--report',B/('fixture-'+arm+'.sites')])
    sys.exit(0)
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
arm=sys.argv[1];commands=['/bin/busybox mkdir -p /sys /dev','/bin/busybox mount -t sysfs sysfs /sys']
if arm=='native':
    image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(OLD/'module/oracle.ko','oracle.ko'),(OLD/'execute-native','execute')]
    commands+=['/bin/busybox insmod /oracle.ko > /output/module.log 2>&1','/bin/busybox mknod /dev/u_guarded_oracle c 240 0','/execute > /output/records 2>&1','echo $? > /output/rc']
elif arm=='after':
    image=IMAGE/'arch/x86/boot/bzImage';files=[(OLD/'execute-bpf','execute'),(B/'fixture-after.o','program.o'),(B/'fixture-after.fields','fields')]
    commands+=['/execute /program.o /fields > /output/records 2>&1','echo $? > /output/rc']
else:
    assert arm=='controls';image=IMAGE/'arch/x86/boot/bzImage';files=[(P/'loader','loader'),(B/'fixture-before.o','before.o'),(B/'fixture-before.fields','before.fields')]
    commands+=['/loader /before.o /output/before /before.fields > /output/before.load.log 2>&1']
outputs=m.guest('fixture-'+arm,image,'\n'.join(commands),files)
for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(arm,outputs.get('rc',b'').decode().strip())
