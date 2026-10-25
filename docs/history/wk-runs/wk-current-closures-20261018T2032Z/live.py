"""Use the common named-session runner on every prepared admission gain."""
from pathlib import Path
import csv,gzip,hashlib,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from entry_build import build
from runtime.measure.measurement_build import build_count_observer
from runtime.link.pipeline import run_plan
from runtime.measure.measurement import table
BUILD=ROOT/'.build/wk-whole-kernel/wk-current-gains-entry-20261018T2041Z'
RAW=ROOT/'results/wk-open-image-20261018T152115Z/object-closure'/OUT.name/'entry-offers'
prepared=json.loads((BUILD/'prepared/functions.json').read_text())
with gzip.open(BUILD/'manifest.json.gz','rt')as f:manifest={r['function']:r for r in json.load(f)}
extracted=[]
for r in prepared:
 diagnostic=r.get('diagnostic',{});reason=diagnostic.get('refusal')or r.get('reason','')
 if diagnostic.get('refused'):
  reason=';'.join(x.get('reason')or';'.join(v.get('status','')for v in x.get('dependencies',[]))for x in diagnostic['refused'])
 extracted.append(dict(function=r['function'],id=manifest[r['function']]['id'],status=r['status'],stage=r.get('stage',''),reason=reason,new_links=0))
table(OUT,'entry-offers',extracted)
table(OUT,'entry-offer-counts',[dict(offered=len(prepared),emitted=sum(r['status']=='emitted'for r in prepared),refused=sum(r['status']!='emitted'for r in prepared),new_KVM_calls='pending',new_links='pending')])
ready=[r for r in prepared if r['status']=='emitted'];assert len(ready)==5
sites=BUILD/'ready.json';sites.write_text(json.dumps(ready));(OUT/'ready.json').write_bytes(sites.read_bytes())
base=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T152115Z'
build(sites,ROOT/'kernel',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a',base/'field_authority.o',base/'field_authority_load.o',BUILD/'runtime',RAW/'runtime-build',independent=True)
build_count_observer(BUILD,RAW/'runtime-build',ROOT/'kernel')
names=[r['function']for r in ready]
(BUILD/'sample-plan.json').write_text(json.dumps([dict(function=r['function'],slot=i,result_bits=r['site']['result_bits'],scalar_differential=False)for i,r in enumerate(ready)]))
workload=BUILD/'workload.sh';workload.write_text('''#!/bin/busybox sh
set -eu
base=/tmp/wk-gains-$$
mkdir -p "$base/source" "$base/dest"
cd "$base"
i=0
while [ "$i" -lt 32 ]; do printf 'entry-%s\n' "$i" > "source/item-$i"; i=$((i+1)); done
tar cf payload.tar source
tar xf payload.tar -C dest
for f in source/*; do cmp "$f" "dest/$f"; done
find source -type f | sort
cat source/* | sort
printf '<6>wk-current-gains-live-check\n' > /dev/kmsg
cd /
rm -rf "$base"
''');workload.chmod(0o755)
commands=[dict(op='status')]
for i,action in enumerate([None,'link_all','unlink','link_all','unlink']):
 if action:commands.append(dict(op=action,**(dict(functions=names)if action=='unlink'else{})))
 commands.append(dict(op='exec',argv=['/bin/busybox','sh','/workload.sh'],stdout='/output/workload-'+str(i)+'.txt'))
 commands.append(dict(op='status'))
request=BUILD/'commands.jsonl';request.write_text(''.join(json.dumps(c)+'\n'for c in commands))
plan=dict(image='/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage',
 files={'function-link':str(BUILD/'runtime/controller'),'manager.o':str(BUILD/'runtime/function_entries.bpf.o'),'observer.o':str(BUILD/'observer.o'),'sample-plan.json':str(BUILD/'sample-plan.json'),'workload.sh':str(workload)},
 controller='function-link',manager='manager.o',sessions=[dict(scope='global',catalog=str(sites),commands=str(request),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o')],
 native='/bin/busybox sh /workload.sh > /output/native.txt',
 compare=[dict(native='native.txt',compiled='workload-'+str(i)+'.txt')for i in range(5)],memory_mib=2048,timeout_seconds=600)
session=BUILD/'live-plan.json';session.write_text(json.dumps(plan,indent=2));(OUT/'live-plan.json').write_bytes(session.read_bytes())
with zipfile.ZipFile(RAW/'runtime-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
 for name,path in plan['files'].items():z.write(path,'build/'+name)
 z.write(sites,'build/ready.json');z.write(request,'build/commands.jsonl');z.write(session,'build/live-plan.json')
 for r in ready:
  for key in ['object','fields']:z.write(r[key],'components/'+r['function']+'/'+key)
 for p in list((ROOT/'runtime/link/host').glob('*'))+list((ROOT/'experiments/rt-live').glob('*.h'))+[ROOT/'experiments/rt-live/function_entries.bpf.c',ROOT/'experiments/rt-live/entry_build.py',ROOT/'runtime/link/pipeline.py',ROOT/'runtime/link/catalogs.py',ROOT/'runtime/link/transactions.py']:
  if p.is_file():z.write(p,'source/'+str(p.relative_to(ROOT)))
 z.write(__file__,'source/live.py')
(RAW/'live.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
run_plan(['--plan',str(session),'--work',str(BUILD/'guests'),'--out',str(RAW/'live'),'--guest-jobs','1'])
