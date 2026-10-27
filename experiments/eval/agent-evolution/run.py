#!/usr/bin/env python3
"""Run the prepared two-process agent-evolution experiment in real KVM."""
from pathlib import Path
import argparse,gzip,json,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest

def main():
 p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--label',default='two-process');p.add_argument('--native',action='store_true');p.add_argument('--vma-budget',type=int,default=4);p.add_argument('--order',choices=['BP','PB'],default='BP');p.add_argument('--rounds',type=int,default=3);a=p.parse_args()
 if a.rounds<3 or a.rounds>31 or not a.rounds%2:p.error('--rounds must be odd and between3 and31')
 s=json.loads(a.state.read_text());work=Path(s['build']);raw=Path(s['raw'])
 exact=['tools/componentizer/component_link/process_version_router.cpp','experiments/eval/agent-evolution/controller.cpp','experiments/eval/agent-evolution/run.py','experiments/rt-live/component_run.py','tools/kvm_guest/__init__.py','tools/kvm_guest/__main__.py','tools/kvm_guest/memory.py','tools/kvm_guest/export.c']
 with tarfile.open(raw/'experiment-source.tar.gz','w:gz')as t:
  for n in exact:t.add(ROOT/n,arcname=n,recursive=False)
 files={name:work/source for name,source in [('controller','controller'),('manager.o','manager.o'),('inactive.o','inactive.o'),('active.o','active.o'),('fields.tsv','original-fields.tsv'),('faulty.o','faulty-component.o'),('faulty-fields.tsv','faulty-fields.tsv'),('sites.json','sites.json')]}
 with tarfile.open(raw/'prepared-tools.tar.gz','w:gz')as t:
  for n in ['controller','manager.o','process-router','entry-abi','entry-points-emitted']:t.add(work/n,arcname=n,recursive=False)
 export=work/'export-results'
 export.write_text("""/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/version > /output/version
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
echo RT_COMPONENT_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64
echo RT_COMPONENT_RESULTS_END
echo RT_COMPONENT_COMPLETE
/bin/busybox sleep 1
/bin/busybox poweroff -f
""")
 files['export-results']=export
 launch='exec /controller '+('native 'if a.native else'')+'--vma-budget='+str(a.vma_budget)+' --order='+a.order+' --rounds='+str(a.rounds)+' > /output/controller.log 2>&1\n'
 guest(work/'guest',raw,ROOT/'results/rt-context8459-20261016-01/execution-image/bzImage',files,launch,a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((raw/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 for n in ['loads.csv','summary.json','checks.csv']:
  p=raw/a.label/(n+'.gz')
  if p.exists():print(n,gzip.decompress(p.read_bytes()).decode()[-2200:],flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
