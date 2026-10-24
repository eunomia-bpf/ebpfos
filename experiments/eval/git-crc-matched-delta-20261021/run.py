#!/usr/bin/env python3
"""Qualify retained CRC on a fresh delta-rich pack before a disjoint future pack."""
import argparse,csv,gzip,json,os,random,shutil,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic_ns();a.work_root.mkdir(parents=True,exist_ok=True);history=max(int(next(csv.DictReader(gzip.open(a.source_run/f'compiled-{i}/decision.csv.gz','rt')))['fee_ns'])for i in [1,2]);seeds=dict(calibration=0x574B44454C544134,future=0x574B44454C544135)
 plan=dict(existing_proposal=True,prior_runs=[],history_charge_ns=history,selected_before_run_ns=time.time_ns(),seeds=seeds,objects=32,future_jobs=8192,source_run=str(a.source_run.resolve()),scope='unchanged retained four-byte CRC; both packs fixed before construction and qualification, each four random64KiB bases/eight append-only revisions per base; uniform is transport slot only; unchanged5percent/24of32 and8192-job cost rule; no future execution for rejected proposals; current fixture construction/preparation charged; harness/reporting/billing unpriced; historical authoring unpaid');packed(out/'proposal-plan.json.gz',plan);packed(out/'current-prefix.json.gz',dict(ns=0,scope='no new candidate authoring; current fixture work charged through qualification; earlier research/harness/reporting/billing excluded'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 fixture=out/'fixtures';fixture.mkdir();work=Path(tempfile.mkdtemp(prefix=out.name+'-fixtures-',dir=a.work_root.resolve()));(fixture/'work').symlink_to(work,target_is_directory=True);repo=work/'fixture.git';state=dict(complete=False,KVM_boots=0,phase='fixtures');packed(out/'state.json.gz',state);env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
 def command(label,argv,data=None):
  r=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd='/var/tmp',env=env);(fixture/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return r.stdout
 try:
  command('init',['git','init','--bare','--initial-branch=main','-q',repo]);facts={}
  for phase,seed in seeds.items():
   target=out/phase;target.mkdir();(target/'work').symlink_to(work/phase,target_is_directory=True);case=work/phase/'uniform';case.mkdir(parents=True);rng=random.Random(seed);objects=[];source_bytes=0
   for group in range(4):
    base=rng.randbytes(65536)
    for version in range(8):
     payload=base+('\nWK matched delta revision group=%d version=%d seed=%d\n'%(group,version,seed)).encode();source_bytes+=len(payload);objects.append(command(phase+'-object-'+str(group)+'-'+str(version),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],payload).strip())
   data=command(phase+'-pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--delta-base-offset','--window=10','--depth=50','--threads=1'],b'\n'.join(oid+b' group-'+str(i//8).encode()for i,oid in enumerate(objects))+b'\n');(case/'input.pack').write_bytes(data);expected=command(phase+'-index',['git','index-pack','-o',case/'input.idx',case/'input.pack']).strip();(case/'expected.hash').write_bytes(expected);verification=command(phase+'-verify-pack',['git','verify-pack','-v',case/'input.idx']).decode();entries=[l.split()for l in verification.splitlines()if len(l.split())in(5,7)and l.split()[1]=='blob'];deltas=[e for e in entries if len(e)==7];(case/'input.idx').rename(case/'expected.idx')
   if len(entries)!=32 or len(deltas)<24:raise ValueError(phase+' did not produce preselected delta-rich pack')
   facts[phase]=dict(seed=seed,distinct_objects=len(set(objects)),source_bytes=source_bytes,pack_bytes=len(data),index_bytes=(case/'expected.idx').stat().st_size,expected_hash=expected.decode(),delta_objects=len(deltas),full_objects=len(entries)-len(deltas),max_delta_depth=max(int(e[5])for e in deltas),stored_delta_and_full_bytes=sum(int(e[2])for e in entries),transport_slot='uniform',future_distribution='four random bases with eight append-only revisions each');packed(target/'fixture-uniform.json.gz',facts[phase])
   with tarfile.open(target/'work.tar.gz','w:gz')as archive:archive.add(case,arcname='work/uniform')
  facts['future']['calibration_expected_hash']=facts['calibration']['expected_hash'];packed(fixture/'fixture-uniform.json.gz',facts['future']);packed(fixture/'packs.json.gz',facts);shutil.rmtree(repo)
  with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:
   for phase in seeds:archive.add(work/phase,arcname='work/'+phase)
  prefix=time.monotonic_ns()-started;packed(out/'fixture-cost.json.gz',dict(ns=prefix,scope='both deterministic packs and archives; charged in shared preparation'));state['phase']='qualification';packed(out/'state.json.gz',state)
  r=subprocess.run([sys.executable,HERE.parent/'git-crc-four-steps-20261021/qualify.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',out/'calibration','--future-fixtures',out/'future','--current-prefix-ns',str(prefix),'--history-charge-ns',str(history),'--work-root',a.work_root.resolve(),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/matched-delta-child'/out.name],cwd=ROOT);child=record(out/'resident/state.json.gz');state.update(child,returncode=r.returncode);state['complete']=child['complete']and r.returncode==0
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  if repo.exists():shutil.rmtree(repo)
  if not(fixture/'work.tar.gz').exists():
   with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:
    for entry in work.iterdir():archive.add(entry,arcname='work/'+entry.name)
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
