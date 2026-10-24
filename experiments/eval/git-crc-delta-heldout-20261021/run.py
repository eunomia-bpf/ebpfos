#!/usr/bin/env python3
"""Measure fixed CRC evolution on real delta-compressed related source revisions."""
import argparse,gzip,importlib.util,json,os,shutil,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic_ns();fixture=out/'fixtures';fixture.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);work=Path(mkdtemp(prefix=out.name+'-fixtures-',dir=a.work_root.resolve()));(fixture/'work').symlink_to(work,target_is_directory=True);repo=work/'fixture.git';env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
 prior=record(a.fixtures/'plan.json.gz');revision=prior['source_revision'];plan=dict(selected_before_run_ns=time.time_ns(),source_revision=revision,selection='first8 lexically sorted qualifying C files: first4 calibration, next4 future;8 distinct related64KiB source revisions per file; ordinary Git delta compression selected before timing',objects=32,bytes_per_object=65536,calibration_fixtures=str(a.fixtures.resolve()),source_run=str(a.source_run.resolve()),future_jobs=8192,scope='existing four-byte CRC component and fixed two-control cost rule; two disjoint delta-compressed source-revision packs; no new source proposal; fixture construction and current preparation charged; harness authoring,reporting,billing excluded; historical source authoring retained unpaid')
 packed(out/'heldout-plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='future fixture');packed(out/'state.json.gz',state)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv,data=None):
  result=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd='/var/tmp',env=env);(fixture/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();return result.stdout
 try:
  listing=command('source-list',['git','-C',ROOT/'kernel','ls-tree','-r','-l',revision]).decode();eligible=[]
  for line in listing.splitlines():
   metadata,path=line.split('\t',1);parts=metadata.split()
   if path.startswith(('fs/','kernel/','mm/'))and path.endswith('.c')and parts[1]=='blob'and int(parts[3])>=65536:eligible.append(path)
  paths=sorted(eligible)[:8]
  if len(paths)!=8:raise ValueError('fewer than8 qualifying files')
  packed(fixture/'source-files.json.gz',[dict(path=path,bytes=65536,stage='calibration'if index<4 else'future')for index,path in enumerate(paths)])
  command('init',['git','init','--bare','--initial-branch=main','-q',repo]);metadata=[]
  for phase,selected in [('calibration',paths[:4]),('future',paths[4:])]:
   objects=[];source_bytes=0
   for index,path in enumerate(selected):
    base=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'show',revision+':'+path])[:65536]
    for version in range(8):
     payload=base+('\n/* WK related source revision %02d group %02d: %s */\n'%(version,index,phase)).encode();source_bytes+=len(payload)
     oid=command(phase+'-object-'+str(index)+'-'+str(version),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],payload).strip()
     objects.append((oid,path))
   case=work/phase/'source';case.mkdir(parents=True)
   packed_data=command(phase+'-pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--delta-base-offset','--window=10','--depth=50','--threads=1'],b'\n'.join(oid+b' '+path.encode()for oid,path in objects)+b'\n');(case/'input.pack').write_bytes(packed_data)
   expected=command(phase+'-index',['git','index-pack','-o',case/'input.idx',case/'input.pack']).strip();verification=command(phase+'-verify-pack',['git','verify-pack','-v',case/'input.idx']).decode();(case/'input.idx').rename(case/'expected.idx');(case/'expected.hash').write_bytes(expected)
   entries=[line.split()for line in verification.splitlines()if len(line.split())in(5,7)and line.split()[1]=='blob'];deltas=[e for e in entries if len(e)==7]
   if len(entries)!=32 or len(deltas)<24:raise ValueError(phase+' did not produce the preselected delta-rich workload')
   summary=dict(requested_objects=32,distinct_objects=len(set(oid for oid,_ in objects)),source_bytes=source_bytes,pack_bytes=len(packed_data),index_bytes=(case/'expected.idx').stat().st_size,expected_hash=expected.decode(),delta_objects=len(deltas),full_objects=len(entries)-len(deltas),max_delta_depth=max(int(e[5])for e in deltas),pack_window=10,pack_depth_limit=50,source_files=selected)
   metadata.append(summary);target=out/phase;target.mkdir();packed(target/'fixture-source.json.gz',summary)
   with tarfile.open(target/'work.tar.gz','w:gz')as archive:archive.add(case,arcname='work/source')
  if metadata[0]['expected_hash']==metadata[1]['expected_hash']:raise ValueError('calibration/future packs must differ')
  packed(fixture/'delta-packs.json.gz',metadata)
  shutil.rmtree(repo)
  with tarfile.open(fixture/'work.tar.gz','w:gz')as archive:
   for phase in ['calibration','future']:archive.add(work/phase,arcname='work/'+phase)
  prefix=time.monotonic_ns()-started;packed(out/'fixture-cost.json.gz',dict(ns=prefix,scope='current deterministic source selection, future fixture construction and archive; charged in shared preparation'))
  state['phase']='resident evaluation';packed(out/'state.json.gz',state)
  result=subprocess.run([sys.executable,HERE.parent/'git-crc-resident-20261021/run.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',out/'calibration','--future-fixtures',out/'future','--case','source','--work-root',a.work_root.resolve(),'--current-prefix-ns',str(prefix),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/delta-heldout-child'/out.name],cwd=ROOT)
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
