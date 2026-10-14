"""One load-only paired KVM group, with named independent function checks."""
from pathlib import Path
import gzip,json,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-checked-nullability-inputs-20261014';R=ROOT/'results/u-checked-nullability-inputs-20261014'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kw):
 argv=list(argv);argv[argv.index('-m')+1]='4096';return original(argv,*args,**kw)
m.GuestProcess=process
rows=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(rows)==40
files=[(ROOT/'.build/wk-busybox-open-scope-20261014T144219Z/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for row in rows:
 d=B/str(row['id']);label=str(row['id'])+'-'+row['arm'];files.extend([(d/(row['arm']+'.o'),label+'.o'),(d/(row['arm']+'.fields'),label+'.fields')]);commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
outputs=m.guest('scope',ROOT/'.build/p-native-unused-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('receipts',len(outputs))
