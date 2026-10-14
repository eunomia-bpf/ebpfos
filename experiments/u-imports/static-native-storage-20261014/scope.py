"""One scoped comparison of 118 storage and 19 ownership failures; no function is executed."""
from pathlib import Path
import gzip,importlib.util,json,time
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-static-native-storage-20261014';R=ROOT/'results/u-static-native-storage-20261014'
IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';kwargs['timeout']=1800;return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.loads((B/'objects.json').read_text());assert len(rows)==274
for start in range(0,len(rows),24):
 batch=rows[start:start+24];files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for row in batch:
  if not row['compiled']:continue
  d=B/str(row['id']);label=str(row['id'])+'-'+row['arm'];files.extend([(d/(row['arm']+'.o'),label+'.o'),(d/(row['arm']+'.fields'),label+'.fields')])
  commands.extend(['echo BEGIN '+label,'/bin/busybox timeout -s 9 60 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo END '+label+' $?'])
 outputs=m.guest('scope-'+str(start//24),IMAGE,'\n'.join(commands),files)
 for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
 print('completed loads',min(start+24,274),'load files',len(outputs),flush=True)
