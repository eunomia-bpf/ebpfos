"""One paired KVM scope for both measured structural terminator failures."""
from pathlib import Path
import gzip,importlib.util,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-unreachable-exits-20261015';R=ROOT/'results/u-unreachable-exits-20261015'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for x in json.loads((B/'pairs.json').read_text()):
 d=B/str(x['id'])
 for arm in ['before','after']:
  label=str(x['id'])+'-'+arm;files.extend([(d/(arm+'.o'),label+'.o'),(d/'fields',label+'.fields')])
  commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
outputs=m.guest('scope',ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('4 paired loads',len(outputs),'files')
