"""One paired KVM check of the complete eleven-root binding group; load only."""
from pathlib import Path
import gzip,json,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-literal-native-imports-20261014';R=ROOT/'results/u-literal-native-imports-20261014'
s=importlib.util.spec_from_file_location('u_import_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kw):
 argv=list(argv);argv[argv.index('-m')+1]='4096';return original(argv,*args,**kw)
m.GuestProcess=process
rows=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(rows)==11
verbose=len(sys.argv)>1 and sys.argv[1]=='verbose'
loader=ROOT/'.build/wk-busybox-open-scope-20261014T125904Z/loader' if verbose else ROOT/'.build/u-loop-regressions-20261014/stats-loader'
files=[(loader,'loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for x in rows:
 for arm in (['after'] if verbose else ['before','after']):
  d=B/str(x['id']);label=str(x['id'])+'-'+arm;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands+=['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1']
label='scope-verbose' if verbose else 'scope'
outputs=m.guest(label,ROOT/'.build/p-formatted-bindings-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print('receipts',len(outputs))
