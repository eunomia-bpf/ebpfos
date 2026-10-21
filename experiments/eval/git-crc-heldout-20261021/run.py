#!/usr/bin/env python3
"""Qualify the existing CRC proposal, then run a distinct preselected future pack."""
import argparse,gzip,importlib.util,json,os,random,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic_ns();seed=0x574B435243+20261021
 plan=dict(selected_before_run_ns=time.time_ns(),seed=seed,objects=32,bytes_per_object=65536,calibration_fixtures=str(a.fixtures.resolve()),source_run=str(a.source_run.resolve()),future_jobs=8192,scope='existing four-byte proposal versus original Linux CRC and unchanged control; preselected different uniform pack for future jobs, same size and distribution; no new proposal/compiler change; fixture construction and current preparation charged; harness authoring/reporting/billing excluded, carried source authoring charge remains')
 packed(out/'heldout-plan.json.gz',plan)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 state=dict(complete=False,KVM_boots=0,phase='future fixture');packed(out/'state.json.gz',state);fixture=out/'fixtures';fixture.mkdir();w=fixture/'work';w.mkdir();case=w/'uniform';case.mkdir();repo=Path('/var/tmp')/('ebpfos-'+out.name+'-fixture.git');env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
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
  result=subprocess.run([sys.executable,HERE.parent/'git-crc-resident-20261021/run.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--future-fixtures',fixture,'--current-prefix-ns',str(prefix),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/heldout-child'/out.name],cwd=ROOT)
  child=json.loads(gzip.decompress((out/'resident/state.json.gz').read_bytes()));state.update(complete=child['complete'],phase=child['phase'],KVM_boots=child['KVM_boots'],returncode=result.returncode)
  if child.get('error'):state['error']=child['error']
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state)
  import shutil
  if repo.exists():shutil.rmtree(repo)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
