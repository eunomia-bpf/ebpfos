#!/usr/bin/env python3
"""Qualify an existing CRC component, then reuse it on disjoint source files."""
import argparse,gzip,importlib.util,json,os,shutil,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic_ns();fixture=out/'fixtures';fixture.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);work=Path(mkdtemp(prefix=out.name+'-fixtures-',dir=a.work_root.resolve()));(fixture/'work').symlink_to(work,target_is_directory=True);repo=work/'fixture.git';env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
 prior=record(a.fixtures/'plan.json.gz');revision=prior['source_revision'];plan=dict(selected_before_run_ns=time.time_ns(),source_revision=revision,selection='lexically sorted qualifying C source files32..63, disjoint from calibration files0..31; first65536 bytes of each',objects=32,bytes_per_object=65536,calibration_fixtures=str(a.fixtures.resolve()),source_run=str(a.source_run.resolve()),future_jobs=8192,scope='existing four-byte CRC component and fixed two-control cost rule; preselected disjoint source-excerpt pack for future Git jobs; fixture construction and current preparation charged; harness authoring,reporting,billing excluded; source authoring charge retained')
 packed(out/'heldout-plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='future fixture');packed(out/'state.json.gz',state)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv,data=None):
  result=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd='/var/tmp',env=env);(fixture/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();return result.stdout
 try:
  listing=command('source-list',['git','-C',ROOT/'kernel','ls-tree','-r','-l',revision]).decode();eligible=[]
  for line in listing.splitlines():
   metadata,path=line.split('\t',1);parts=metadata.split()
   if path.startswith(('fs/','kernel/','mm/'))and path.endswith('.c')and parts[1]=='blob'and int(parts[3])>=65536:eligible.append(path)
  paths=sorted(eligible)[32:64];calibration=record(a.fixtures/'source-files.json.gz');assert len(paths)==32 and not set(paths)&{item['path']for item in calibration}
  packed(fixture/'source-files.json.gz',[dict(path=path,bytes=65536)for path in paths]);command('init',['git','init','--bare','--initial-branch=main','-q',repo]);objects=[]
  for index,path in enumerate(paths):
   payload=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'show',revision+':'+path])[:65536]
   objects.append(command('object-'+str(index),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],payload).strip())
  case=work/'source';case.mkdir();payload=command('pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--window=0','--depth=0','--threads=1'],b'\n'.join(objects)+b'\n');(case/'input.pack').write_bytes(payload);expected=command('index',['git','index-pack','-o',case/'expected.idx',case/'input.pack']).strip();(case/'expected.hash').write_bytes(expected);old=record(a.fixtures/'fixture-source.json.gz');assert expected.decode()!=old['expected_hash']
  packed(fixture/'fixture-source.json.gz',dict(requested_objects=32,distinct_objects=len(set(objects)),source_bytes=2097152,pack_bytes=len(payload),index_bytes=(case/'expected.idx').stat().st_size,expected_hash=expected.decode(),calibration_expected_hash=old['expected_hash'],calibration_pack_bytes=old['pack_bytes']))
  shutil.rmtree(repo)
  with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:archive.add(case,arcname='work/source')
  prefix=time.monotonic_ns()-started;packed(out/'fixture-cost.json.gz',dict(ns=prefix,scope='current deterministic source selection, future fixture construction and archive; charged in shared preparation'))
  state['phase']='resident evaluation';packed(out/'state.json.gz',state)
  result=subprocess.run([sys.executable,HERE.parent/'git-crc-resident-20261021/run.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--future-fixtures',fixture,'--case','source','--work-root',a.work_root.resolve(),'--current-prefix-ns',str(prefix),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/source-heldout-child'/out.name],cwd=ROOT)
  child=record(out/'resident/state.json.gz');state.update(complete=child['complete'],phase=child['phase'],KVM_boots=child['KVM_boots'],returncode=result.returncode)
  if child.get('error'):state['error']=child['error']
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  if repo.exists():shutil.rmtree(repo)
  if not(fixture/'work.tar.gz').exists():
   with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:
    for entry in work.iterdir():archive.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
