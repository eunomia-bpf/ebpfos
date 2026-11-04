#!/usr/bin/env python3
"""Qualify retained CRC, then conditionally run a fresh deterministic future pack."""
import argparse,csv,gzip,importlib.util,json,os,random,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic_ns();seed=0x574B524555534532;history=max(int(next(csv.DictReader(gzip.open(a.source_run/f'compiled-{copy}/decision.csv.gz','rt')))['fee_ns'])for copy in [1,2])
 plan=dict(existing_proposal=True,history_charge_ns=history,selected_before_run_ns=time.time_ns(),seed=seed,objects=32,bytes_per_object=65536,calibration_fixtures=str(a.fixtures.resolve()),source_run=str(a.source_run.resolve()),future_jobs=8192,scope='existing four-byte CRC component; fresh future uniform pack fixed before fixture construction and qualification, same2MiB size/distribution; conditional future execution follows unchanged5percent/24of32 and8192-job cost rule; no new source proposal/compiler pass change; fixture construction/current preparation charged; harness creation/reporting/billing excluded; historical authoring unpaid')
 packed(out/'proposal-plan.json.gz',plan);packed(out/'current-prefix.json.gz',dict(ns=0,scope='no new candidate authoring; fixture construction charged through qualification current-prefix; earlier research/harness creation/reporting/billing excluded'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 state=dict(complete=False,KVM_boots=0,phase='future fixture');packed(out/'state.json.gz',state);fixture=out/'fixtures';fixture.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);from tempfile import mkdtemp;work=Path(mkdtemp(prefix=out.name+'-fixtures-',dir=a.work_root.resolve()));w=fixture/'work';w.symlink_to(work,target_is_directory=True);case=w/'uniform';case.mkdir();repo=work/'fixture.git';env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
 def command(label,argv,data=None):
  result=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd='/var/tmp',env=env);(fixture/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();return result.stdout
 try:
  command('init',['git','init','--bare','--initial-branch=main','-q',repo]);rng=random.Random(seed);objects=[]
  for i in range(32):objects.append(command('object-'+str(i),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],rng.randbytes(65536)).strip())
  pack=command('pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--window=0','--depth=0','--threads=1'],b'\n'.join(objects)+b'\n');(case/'input.pack').write_bytes(pack)
  expected=command('index',['git','index-pack','-o',case/'expected.idx',case/'input.pack']).strip();(case/'expected.hash').write_bytes(expected)
  prior=json.loads(gzip.decompress((a.fixtures/'fixture-uniform.json.gz').read_bytes()));assert expected.decode()!=prior['expected_hash']
  packed(fixture/'fixture-uniform.json.gz',dict(seed=seed,requested_objects=32,distinct_objects=len(set(objects)),source_bytes=2097152,pack_bytes=len(pack),index_bytes=(case/'expected.idx').stat().st_size,expected_hash=expected.decode(),calibration_expected_hash=prior['expected_hash']))
  with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:archive.add(case,arcname='work/uniform')
  prefix=time.monotonic_ns()-started;packed(out/'fixture-cost.json.gz',dict(ns=prefix,scope='current deterministic future fixture construction and archive; included in shared preparation'))
  state['phase']='resident evaluation';packed(out/'state.json.gz',state)
  result=subprocess.run([sys.executable,HERE.parent/'git-crc-four-steps-20261021/qualify.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--future-fixtures',fixture,'--current-prefix-ns',str(prefix),'--history-charge-ns',str(history),'--work-root',a.work_root.resolve(),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/fresh-reuse-child'/out.name],cwd=ROOT)
  child=json.loads(gzip.decompress((out/'resident/state.json.gz').read_bytes()));state.update(complete=child['complete']and result.returncode==0,phase=child['phase'],KVM_boots=child['KVM_boots'],returncode=result.returncode)
  if child.get('error'):state['error']=child['error']
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  import shutil
  if repo.exists():shutil.rmtree(repo)
  if not(fixture/'work.tar.gz').exists():
   with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:
    for entry in work.iterdir():archive.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
