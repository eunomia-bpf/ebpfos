"""Replay only loads whose debug-name filter selected extra unused rows."""
from pathlib import Path
import gzip,importlib.util,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-static-native-storage-20261014';R=ROOT/'results/u-static-native-storage-20261014'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
rows=json.loads((B/'objects.json').read_text());files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys'];changed=[]
for x in rows:
 if x['arm']!='after':continue
 id=x['id'];d=B/str(id);old=(d/'after.fields').read_bytes();same=(d/'before.fields').read_bytes()
 if old==same:continue
 label=str(id)+'-after';changed.append(id)
 (R/('initial-authority-'+str(id)+'.tsv.gz')).write_bytes(gzip.compress(old))
 for p in R.glob('scope-'+label+'.*.gz'):p.rename(R/('initial-authority-'+p.name))
 (d/'after.fields').write_bytes(same)
 files.extend([(d/'after.o',label+'.o'),(d/'after.fields',label+'.fields')])
 commands.extend(['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1'])
assert changed==[6296],changed
outputs=m.guest('authority-correction',ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('scope-'+name+'.gz')).write_bytes(gzip.compress(data))
print('replayed exact baseline authority for',changed)
