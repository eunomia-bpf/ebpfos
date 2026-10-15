"""Complete ownership17 paired KVM load scope; no source mutator executes."""
from pathlib import Path
import gzip,importlib.util,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-forwarding-20261015';R=ROOT/'results/u-native-forwarding-20261015'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.loads((B/'objects.json').read_text());assert len(rows)==34
for start in range(0,len(rows),18):
 files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for row in rows[start:start+18]:
  d=B/str(row['id']);arm=row['arm'];label=str(row['id'])+'-'+arm;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')])
  commands.append('/bin/busybox timeout -s 9 60 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
 outputs=m.guest('scope-'+str(start//18),ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
 print('completed',min(start+18,len(rows)),'of34',flush=True)
