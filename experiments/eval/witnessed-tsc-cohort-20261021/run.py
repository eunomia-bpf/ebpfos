#!/usr/bin/env python3
"""Remeasure all22 existing controlled witnessed recipes on eligible TSC."""
import argparse,csv,gzip,io,json,subprocess,sys,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--cohort-run',type=Path,default=ROOT/'results/wk-witnessed-compiler-refresh-20261021-01');p.add_argument('--normal-run',type=Path,default=ROOT/'results/wk-witnessed-normalized-time-20261021-01');p.add_argument('--sched-run',type=Path,default=ROOT/'results/wk-witnessed-sched-graph-20261021-02');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='catalog');packed(out/'state.json.gz',state)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 catalog=None
 try:
  targets=record(a.cohort_run/'compile-outcomes.json.gz');rows=[dict(fixture=t['function'],function=t['function'],source_run=str((a.cohort_run/t['function']).resolve()))for t in targets if t['compiled']];rows.extend(dict(fixture=name,function=name,source_run=str(path.resolve()))for name,path in [('set_normalized_timespec64',a.normal_run),('vruntime_eligible',a.sched_run)])
  if len(rows)!=22 or len({r['fixture']for r in rows})!=22:raise ValueError('expected the20 existing recipes plus normalization/scheduler, without duplicated fixture paths')
  stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=['fixture','function','source_run'],lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();(out/'catalog.csv.gz').write_bytes(gzip.compress(data));a.work_root.mkdir(parents=True,exist_ok=True)
  with tempfile.NamedTemporaryFile(prefix=out.name+'-catalog-',suffix='.csv',dir=a.work_root,delete=False)as file:catalog=Path(file.name);file.write(data)
  packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),functions=22,clock='tsc',cohort_run=str(a.cohort_run.resolve()),normal_run=str(a.normal_run.resolve()),sched_run=str(a.sched_run.resolve()),scope='reuse the same22 controlled fixture bodies/native objects; common selected-clock0–16384-call protocol; no new source compiler pass,coverage or agent decision'))
  state['phase']='KVM cohort';packed(out/'state.json.gz',state);argv=[sys.executable,HERE.parent/'witnessed-request-scale-20261021/run.py','--out',out/'cohort','--catalog',catalog,'--clock','tsc','--work-root',a.work_root.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/tsc-cohort-child'/out.name];result=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/'cohort-run.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr));child=record(out/'cohort/state.json.gz');state.update(complete=child['complete']and result.returncode==0,KVM_boots=child['KVM_boots'],returncode=result.returncode,phase=child['phase'])
  if child.get('error'):state['error']=child['error']
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  if catalog is not None:catalog.unlink(missing_ok=True)
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started));argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
