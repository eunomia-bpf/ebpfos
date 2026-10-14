"""Complete the timed-out named check with diagnostic verbosity only reduced."""
from pathlib import Path
import gzip,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-current-loops-20261014';R=ROOT/'results/u-current-loops-20261014'
spec=importlib.util.spec_from_file_location('u_iterator_retry',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv=list(argv);argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
d=B/'13789';files=[(ROOT/'.build/u-loop-regressions-20261014/stats-loader','loader'),(d/'after.o','root.o'),(d/'after.fields','root.fields')]
result=m.guest('retry',ROOT/'.build/p-native-body-retention-20261014/image/arch/x86/boot/bzImage','/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/bin/busybox timeout -s 9 180 /loader /root.o /output/root /root.fields > /output/load.log 2>&1\necho $? > /output/rc',files)
for name,data in result.items():(R/('retry-'+name+'.gz')).write_bytes(gzip.compress(data))
print('receipts',len(result),flush=True)
