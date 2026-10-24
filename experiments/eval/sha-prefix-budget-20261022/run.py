#!/usr/bin/env python3
"""Replay recorded SHA wall batches against fixed budgets; no guest execution."""
import argparse,csv,gzip,io,json,subprocess,sys,tarfile,tempfile,time
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-cpu-scale-20261022-03');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve())),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=out/'work';w.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve())),target_is_directory=True)
 source=a.source_run.absolute();state=record(source/'state.json.gz');assert state['complete'];plan=record(source/'plan.json.gz');fee_runs=[Path(x)for x in plan.get('prior_runs',[])]+[source];charges=[]
 for index,run in enumerate(fee_runs):
  data=(run/'clock.json.gz').read_bytes();(out/f'source-clock-{index}.json.gz').write_bytes(data);clock=record(run/'clock.json.gz');ns=int(clock['ns'])if'ns'in clock else int(Decimal(str(clock['seconds']))*10**9);charges.append(dict(source=str(run),ns=ns,KVM_attempts=record(run/'state.json.gz').get('KVM_attempts',0)))
 fee=sum(x['ns']for x in charges);packed(out/'plan.json.gz',dict(selected_before_replay_ns=time.time_ns(),source_run=str(source),workers=[1,2,4,8,16],horizons=[1024,8192],copies=[1,2],size=64<<20,fee_ns=fee,charges=charges,new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0,scope='retrospective wall-time budget scenarios,not a new qualification,publication or future observation;charge recorded source-study execution prefixes through guest execution,including concurrent guests once;copies are separate scenarios sharing that observed fee,not additive savings',method='floor(batch_ns/workers),upper median over all40 paired batches;at least5percent gain and75percent paired wins;original-only credit is optimistic because unchanged-replacement control was not measured in this cohort',exclusions='source final archival/report/audit work,earlier SHA search and fixture development,planning,authoring,replay/reporting and billing unpriced;additional qualification and rollout costs excluded;break-even is projected,not observed payback'))
 for name in ['run.py','report.py','audit.py','select.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return r.stdout
 command('selector-build',['clang++-18','-O2','-Wall','-Wextra','-Werror',HERE/'select.cpp','-o',w/'select'])
 decisions=[]
 for copy in [1,2]:
  data=(source/f'scale-{copy}/batches.csv.gz').read_bytes();(out/f'source-batches-{copy}.csv.gz').write_bytes(data);path=w/f'batches-{copy}.csv';path.write_bytes(gzip.decompress(data))
  for workers in [1,2,4,8,16]:
   for horizon in [1024,8192]:
    result=command(f'select-{copy}-{workers}-{horizon}',[w/'select',path,workers,horizon,fee]);rows=list(csv.DictReader(io.StringIO(result.decode())));assert len(rows)==1;decisions.append(dict(copy=copy,**rows[0]))
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(decisions[0]),lineterminator='\n');writer.writeheader();writer.writerows(decisions);(out/'decisions.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode()))
 with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
  for path in w.iterdir():archive.add(path,arcname='work/'+path.name)
 (out/'work.tar.gz.partial').replace(out/'work.tar.gz');packed(out/'state.json.gz',dict(complete=True,new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.absolute()]
 command('report',argv);command('audit',[sys.executable,HERE/'audit.py',out]);print('20 recorded-price scenarios;zero new KVM runs or agent credit',flush=True)
if __name__=='__main__':main()
