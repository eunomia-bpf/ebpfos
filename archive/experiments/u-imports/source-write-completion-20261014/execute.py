"""Run the scalar storage representative on separate L1 and native guests."""
from pathlib import Path
import gzip,json,subprocess,importlib.util,sys,os
ROOT=Path(__file__).resolve().parents[3]
B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014'
S=Path(__file__).resolve().parent;P=ROOT/'.build/wk-busybox-open-scope-20261014T163005Z'
IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
def run(label,args):
    args=list(map(str,args));p=subprocess.run(args,capture_output=True)
    (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
    p.check_returncode();return p.stdout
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
