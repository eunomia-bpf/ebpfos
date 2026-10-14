"""One load-only KVM check of the complete three-function authority group."""
from pathlib import Path
import gzip,json,importlib.util,sys
ROOT=Path(__file__).resolve().parents[3]
B=ROOT/'.build/u-scalar-storage-authority-20261014'
R=ROOT/'results/u-scalar-storage-authority-20261014'
spec=importlib.util.spec_from_file_location('u_scalar_authority_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
    # Mutate the launch list so the helper records the effective arguments.
    argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.load(gzip.open(R/'pairs.json.gz','rt'));assert len(rows)==3
files=[(ROOT/'.build/wk-busybox-open-scope-20261014T163005Z/loader','loader')]
commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for row in rows:
    for arm in ['before','after']:
        d=B/str(row['id']);label=str(row['id'])+'-'+arm
        files.extend([(d/'original.o',label+'.o'),(d/(arm+'.fields'),label+'.fields')])
        commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
outputs=m.guest('scope',ROOT/'.build/p-trace-bindings-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('receipts',len(outputs))
