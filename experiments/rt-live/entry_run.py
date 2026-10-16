#!/usr/bin/env python3
"""Run one linked component at real entries, with separate native KVM arms."""
import argparse,json,gzip,concurrent.futures,traceback,csv,io
from pathlib import Path
from component_run import guest
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','out','image','object','fields','sites','controller','manager','observer']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--arm',choices=['all','native','compiled','failure'],default='all')
 p.add_argument('--jobs',type=int,default=2)
 p.add_argument('--observe',action='store_true',help='attach removable entry/exit timing observers; disabled for the direct call path')
 p.add_argument('--cpu-hotplug',action='store_true',help='exercise an offline/online CPU cycle in every BusyBox block')
 p.add_argument('--scheduler-load',type=Path,help='run ordinary RR workers as part of every BusyBox block')
 a=p.parse_args();w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 files={'component.o':a.object.resolve(),'fields.tsv':a.fields.resolve(),'entries.json':a.sites.resolve(),
        'controller':a.controller.resolve(),'manager.o':a.manager.resolve(),'observer.o':a.observer.resolve(),
        'workload':HERE/'workload.sh'}
 if a.scheduler_load:files['scheduler-load']=a.scheduler_load.resolve()
 def run(arm):
  output=o/arm
  try:
   guest(w/arm,output,a.image.resolve(),files,
    'RT_OBSERVE_CALLS='+('1'if a.observe else'0')+' RT_CPU_HOTPLUG='+('1'if a.cpu_hotplug else'0')+' /bin/busybox taskset -c 0 /controller /component.o /fields.tsv /entries.json /manager.o /observer.o '+arm+
    ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',arm)
   rc=int(gzip.decompress((output/arm/'controller.rc.gz').read_bytes()))
   summary_path=output/arm/'summary.json.gz'
   if not summary_path.exists():raise RuntimeError(f'{arm}: controller exited {rc} before completing the group; inspect controller.log')
   summary=json.loads(gzip.decompress(summary_path.read_bytes()))
   if arm=='failure':
    journal=list(csv.DictReader(io.StringIO(gzip.decompress((output/arm/'journal.csv.gz').read_bytes()).decode())))
    rollback=[row for row in journal if row['step']=='workload-failed-rollback']
    if not rc or not summary['injected_failure'] or not rollback or any(row['result']!='0' or row['active_version']!='0' for row in rollback):
     raise RuntimeError('failed workload did not roll back the whole set')
    if journal[-1]['step']!='close' or journal[-1]['active_version']!='-1':raise RuntimeError('journal owner did not close')
   if arm!='failure' and (rc or summary['errors']):raise RuntimeError(str(summary))
   return dict(arm=arm,controller_rc=rc,summary=summary)
  except BaseException:
   output.mkdir(parents=True,exist_ok=True);(output/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));raise
 arms=['native','compiled','failure'] if a.arm=='all' else [a.arm]
 with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,a.jobs)) as pool:
  results=list(pool.map(run,arms))
 (o/'completion.json.gz').write_bytes(gzip.compress(json.dumps(results).encode()))
 print(json.dumps(results),flush=True)
if __name__=='__main__':main()
