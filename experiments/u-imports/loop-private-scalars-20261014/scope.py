"""One load-only KVM group for all four measured jump-limit roots."""
from pathlib import Path
import gzip, importlib.util, json, sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-verifier-jumps-20261014';R=ROOT/'results/u-verifier-jumps-20261014'
P=ROOT/'.build/wk-busybox-open-scope-20261014T163005Z';IMAGE=ROOT/'.build/p-trace-bindings-bulk-20261014/image/arch/x86/boot/bzImage'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(rows)==8
detail=len(sys.argv)>1 and sys.argv[1]=='detail'
if detail:rows=[r for r in rows if r['id']==12108 and r['arm']=='after']
files=[(P/'loader' if detail else B/'stats-loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for row in rows:
 d=B/str(row['id']);label=str(row['id'])+'-'+row['arm'];files.extend([(d/(row['arm']+'.o'),label+'.o'),(d/(row['arm']+'.fields'),label+'.fields')]);commands.extend(['echo BEGIN '+label,'/bin/busybox timeout -s 9 30 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo END '+label+' $?'])
outputs=m.guest('scope-detail' if detail else 'scope-stats',IMAGE,'\n'.join(commands),files)
for name,data in outputs.items():(R/(('detail-' if detail else 'scope-')+name+'.gz')).write_bytes(gzip.compress(data))
print('load receipts',len(outputs))
