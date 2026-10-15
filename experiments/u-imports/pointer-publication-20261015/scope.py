"""Complete paired two-function group and seventeen ownership controls."""
from pathlib import Path
import gzip,importlib.util,json
from prepare import ROOT,B,R,IMAGES
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.loads((B/'objects.json').read_text());assert len(rows)==38
for group in ['ownership','publication']:
 selected=[r for r in rows if r['group']==group]
 for start in range(0,len(selected),18):
  files=[(B/'binaries/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
  for row in selected[start:start+18]:
   d=B/str(row['id']);arm=row['arm'];label=str(row['id'])+'-'+arm
   files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')])
   commands.append('/bin/busybox timeout -s 9 60 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
  outputs=m.guest(group+'-'+str(start//18),IMAGES[group]/'arch/x86/boot/bzImage','\n'.join(commands),files)
  for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
  print(group,min(start+18,len(selected)),'/',len(selected),'complete',flush=True)
