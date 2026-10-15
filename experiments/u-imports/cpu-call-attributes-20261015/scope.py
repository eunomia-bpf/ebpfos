"""Complete ownership17 paired KVM load scope; no source mutator executes."""
from pathlib import Path
import gzip,importlib.util,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-cpu-call-attributes-20261015';R=ROOT/'results/u-cpu-call-attributes-20261015'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.loads((B/'objects.json').read_text());assert len(rows)==34
for mode in ['same','different']:
 for arm in ['before','after']:
  rows.append(dict(id='sharing-'+mode,arm=arm))
for start in range(0,len(rows),18):
 files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for row in rows[start:start+18]:
  d=B/str(row['id']);arm=row['arm'];label=str(row['id'])+'-'+arm
  obj=B/(label+'.o')if str(row['id']).startswith('sharing-')else d/(arm+'.o')
  fields=B/'12010/before.fields'if str(row['id']).startswith('sharing-')else d/(arm+'.fields')
  files.extend([(obj,label+'.o'),(fields,label+'.fields')])
  commands.append('/bin/busybox timeout -s 9 60 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
 outputs=m.guest('scope-'+str(start//18),ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
 print('completed',min(start+18,len(rows)),'of'+str(len(rows)),flush=True)
