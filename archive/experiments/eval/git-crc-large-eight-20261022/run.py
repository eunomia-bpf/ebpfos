#!/usr/bin/env python3
"""Qualify retained CRC on a predeclared 16 MiB uniform pack at eight callers."""
import argparse,csv,gzip,json,os,random,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);raw_backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve()));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(raw_backing,target_is_directory=True)
 a.work_root.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix=out.name+'-fixtures-',dir=a.work_root.resolve()));fixture=out/'fixtures';fixture.mkdir();(fixture/'work').symlink_to(work,target_is_directory=True)
 seed=0x574B4C4152474538;plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(a.source_run.resolve()),seed=seed,objects=32,bytes_per_object=524288,source_bytes=16777216,callers=8,guest_vcpus=8,future_jobs=8192,future_batches=1024,raw_backing=str(raw_backing),scope='retained CRC, new preselected deterministic16MiB uniform workload; fixed5percent/24of32/8192-job cost rule; no new candidate or compiler change; fixture construction and qualification charged, harness creation/reporting/billing unpriced; historical authoring remains separate and unpaid')
 packed(out/'proposal-plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='fixture construction');packed(out/'state.json.gz',state)
 for name in ['run.py','report.py','control.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null');repo=work/'fixture.git'
 def command(label,argv,data=None):
  result=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd='/var/tmp',env=env);(fixture/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();return result.stdout
 try:
  command('init',['git','init','--bare','--initial-branch=main','-q',repo]);rng=random.Random(seed);objects=[]
  for i in range(plan['objects']):objects.append(command('object-'+str(i),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],rng.randbytes(plan['bytes_per_object'])).strip())
  payload=command('pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--window=0','--depth=0','--threads=1'],b'\n'.join(objects)+b'\n');(work/'uniform.pack').write_bytes(payload)
  expected=command('index',['git','index-pack','-o',work/'uniform.expected.idx',work/'uniform.pack']).strip();(work/'uniform.expected.hash').write_bytes(expected)
  facts=dict(seed=seed,requested_objects=plan['objects'],distinct_objects=len(set(objects)),source_bytes=plan['source_bytes'],pack_bytes=len(payload),index_bytes=(work/'uniform.expected.idx').stat().st_size,expected_hash=expected.decode())
  packed(fixture/'pack-fixtures.json.gz',dict(uniform=facts))
  with tarfile.open(fixture/'work.tar.gz.partial','w:gz')as archive:
   for name in ['uniform.pack','uniform.expected.idx','uniform.expected.hash']:archive.add(work/name,arcname='work/'+name)
  (fixture/'work.tar.gz.partial').replace(fixture/'work.tar.gz');prefix=time.monotonic_ns()-started;packed(out/'fixture-cost.json.gz',dict(ns=prefix,scope='fixture construction and archive before resident preparation; charged through current-prefix'))
  state.update(phase='resident qualification and conditional future');packed(out/'state.json.gz',state)
  argv=[sys.executable,ROOT/'archive/experiments/eval/git-crc-eight-reuse-20261021/run.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',fixture,'--work-root',a.work_root.resolve(),'--uniform-only','--controller',HERE/'control.cpp','--current-prefix-ns',str(prefix),'--report-dir',work/'child-report']
  with(out/'resident-command.log').open('wb')as log:result=subprocess.run(list(map(str,argv)),cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
  (out/'resident-command.log.gz').write_bytes(gzip.compress((out/'resident-command.log').read_bytes()));(out/'resident-command.log').unlink()
  child=json.loads(gzip.decompress((out/'resident/state.json.gz').read_bytes()));state.update(complete=child['complete'],phase=child['phase'],KVM_boots=child['KVM_boots'],returncode=result.returncode)
  if child.get('error'):state['error']=child['error']
  result.check_returncode()
 except Exception as error:
  state.update(complete=False,error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(error,flush=True)
 finally:
  if(out/'resident/state.json.gz').exists():state['KVM_boots']=json.loads(gzip.decompress((out/'resident/state.json.gz').read_bytes()))['KVM_boots']
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
