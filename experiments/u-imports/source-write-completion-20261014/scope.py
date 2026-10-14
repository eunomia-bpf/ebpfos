"""One paired KVM scope of the complete ten-function source-write group."""
from pathlib import Path
import gzip,importlib.util,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for x in json.loads((B/'pairs.json').read_text()):
 d=B/str(x['id'])
 for arm in ['before','after']:
  label=str(x['id'])+'-'+arm;files.extend([(d/('original.o'if arm=='before'else'after.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')])
  commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
outputs=m.guest('scope',ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('20 paired loads',len(outputs),'files')
