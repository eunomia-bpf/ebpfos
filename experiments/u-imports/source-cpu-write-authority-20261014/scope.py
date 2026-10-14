"""Load all seven exact WK objects in one paired KVM cohort; never execute them."""
from pathlib import Path
import gzip,json,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-open-obligations-20261014';R=ROOT/'results/u-open-obligations-20261014'
spec=importlib.util.spec_from_file_location('u_source_cpu_scope',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv=list(argv);argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.load(gzip.open(R/'authority-pairs.json.gz','rt'));assert len(rows)==7
files=[(ROOT/'.build/wk-busybox-open-scope-20261014/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for x in rows:
 for arm in ['before','after']:
  d=B/str(x['id']);label=str(x['id'])+'-'+arm;files.extend([(d/'original.o',label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands+=['echo BEGIN '+label,'/bin/busybox timeout -s 9 90 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo END '+label+' $?']
result=m.guest('scope',ROOT/'.build/u-nullable-trusted-forwarders-20261014/image-fixed/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in result.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('receipts',len(result),flush=True)
