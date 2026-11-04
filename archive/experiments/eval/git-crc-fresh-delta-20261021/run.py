#!/usr/bin/env python3
"""Qualify retained CRC, then conditionally run a fresh deterministic delta-rich future pack."""
import argparse,csv,gzip,importlib.util,json,os,random,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic_ns();seed=0x574B44454C544133;history=max(int(next(csv.DictReader(gzip.open(a.source_run/f'compiled-{copy}/decision.csv.gz','rt')))['fee_ns'])for copy in [1,2])
 plan=dict(existing_proposal=True,prior_runs=[str(p.resolve())for p in a.prior_run],history_charge_ns=history,selected_before_run_ns=time.time_ns(),seed=seed,objects=32,bytes_per_object=65536,calibration_fixtures=str(a.fixtures.resolve()),source_run=str(a.source_run.resolve()),future_jobs=8192,scope='existing four-byte CRC component; fresh delta-rich future pack fixed before fixture construction and qualification; four independent64KiB pseudorandom bases, eight append-only revisions per base; calibration remains the existing uniform pack; uniform is the transport slot name, not a claim about future distribution; conditional future execution follows unchanged5percent/24of32 and8192-job cost rule; no new source proposal/compiler pass change; fixture construction/current preparation charged; harness creation/reporting/billing excluded; historical authoring unpaid')
 packed(out/'proposal-plan.json.gz',plan);packed(out/'current-prefix.json.gz',dict(ns=0,scope='no new candidate authoring; fixture construction charged through qualification current-prefix; earlier research/harness creation/reporting/billing excluded'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 state=dict(complete=False,KVM_boots=0,phase='future fixture');packed(out/'state.json.gz',state);fixture=out/'fixtures';fixture.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);from tempfile import mkdtemp;work=Path(mkdtemp(prefix=out.name+'-fixtures-',dir=a.work_root.resolve()));w=fixture/'work';w.symlink_to(work,target_is_directory=True);case=w/'uniform';case.mkdir();repo=work/'fixture.git';env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
 def command(label,argv,data=None):
  result=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd='/var/tmp',env=env);(fixture/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();return result.stdout
 try:
  command('init',['git','init','--bare','--initial-branch=main','-q',repo]);rng=random.Random(seed);objects=[];source_bytes=0
  for group in range(4):
   base=rng.randbytes(65536)
   for version in range(8):
    payload=base+('\nWK fresh delta revision group=%d version=%d seed=%d\n'%(group,version,seed)).encode()
    source_bytes+=len(payload)
    objects.append(command('object-'+str(group)+'-'+str(version),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],payload).strip())
  pack=command('pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--delta-base-offset','--window=10','--depth=50','--threads=1'],b'\n'.join(oid+b' group-'+str(i//8).encode() for i,oid in enumerate(objects))+b'\n');(case/'input.pack').write_bytes(pack)
  expected=command('index',['git','index-pack','-o',case/'input.idx',case/'input.pack']).strip();(case/'expected.hash').write_bytes(expected)
  prior=json.loads(gzip.decompress((a.fixtures/'fixture-uniform.json.gz').read_bytes()));assert expected.decode()!=prior['expected_hash']
  verification=command('verify-pack',['git','verify-pack','-v',case/'input.idx']).decode();entries=[line.split()for line in verification.splitlines()if len(line.split())in(5,7)and line.split()[1]=='blob'];deltas=[e for e in entries if len(e)==7]
  (case/'input.idx').rename(case/'expected.idx')
  if len(entries)!=32 or len(deltas)<24:raise ValueError('fresh pack did not produce preselected delta-rich workload')
  packed(fixture/'fixture-uniform.json.gz',dict(seed=seed,requested_objects=32,distinct_objects=len(set(objects)),base_bytes=4*65536,source_bytes=source_bytes,stored_delta_and_full_bytes=sum(int(e[2])for e in entries),pack_bytes=len(pack),index_bytes=(case/'expected.idx').stat().st_size,expected_hash=expected.decode(),calibration_expected_hash=prior['expected_hash'],delta_objects=len(deltas),full_objects=len(entries)-len(deltas),max_delta_depth=max(int(e[5])for e in deltas),pack_window=10,pack_depth_limit=50,transport_slot='uniform',future_distribution='four random bases with eight append-only revisions each'))
  with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:archive.add(case,arcname='work/uniform')
  prior_ns=sum(json.loads(gzip.decompress((p/'clock.json.gz').read_bytes()))['ns']for p in a.prior_run);prefix=time.monotonic_ns()-started+prior_ns;packed(out/'fixture-cost.json.gz',dict(ns=prefix,prior_failed_preparation_ns=prior_ns,scope='current deterministic future fixture construction and archive; included in shared preparation'))
  state['phase']='resident evaluation';packed(out/'state.json.gz',state)
  result=subprocess.run([sys.executable,HERE.parent/'git-crc-four-steps-20261021/qualify.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--future-fixtures',fixture,'--current-prefix-ns',str(prefix),'--history-charge-ns',str(history),'--work-root',a.work_root.resolve(),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/fresh-delta-child'/out.name],cwd=ROOT)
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
