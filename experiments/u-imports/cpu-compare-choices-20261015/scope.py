"""One two-root KVM load check on WK's matching image; no target execution."""
from pathlib import Path
import gzip,importlib.util,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-cpu-pointer-compare-20261015';R=ROOT/'results/u-cpu-pointer-compare-20261015'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.loads((B/'objects.json').read_text());rows=[r for r in rows if r['compiled']];assert len(rows)==2
files=[(B/'binaries/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for row in rows:
 d=B/str(row['id'])/row['arm'];label=str(row['id'])
 files.extend([(d/'program.o',label+'.o'),(d/'fields.tsv',label+'.fields')])
 commands.append('/bin/busybox timeout -s 9 60 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
outputs=m.guest('scope',ROOT/'.build/p-native-binding-bulk-20261014/erased-pointers/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('Complete KVM scope: two original candidate loads; target executions zero.',flush=True)
