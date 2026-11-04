#!/usr/bin/env python3
"""Compile four source policies, then evaluate the first emitted candidate/fallback."""
import argparse,concurrent.futures,datetime,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
POLICIES=[('inline2-heuristic',['--owned-inline','--round-unroll','2']),('inline2-selected',['--owned-inline','--round-unroll','2','--round-only-selected']),('private2-selected',['--owned-specialize','--round-unroll','2','--round-only-selected']),('private4-selected',['--owned-specialize','--round-unroll','4','--round-only-selected'])]
def packed(path,value):path.write_bytes(gzip.compress(value))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z');p.add_argument('--jobs',type=int,default=4)
 p.add_argument('--compile-run',type=Path,action='append',default=[],help='reuse the four actual compile attempts, in policy order')
 p.add_argument('--episode-start',help='first observed UTC clock for this authoring/search episode; otherwise use runner start')
 p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03');p.add_argument('--fallback-run',type=Path,default=ROOT/'results/wk-sha-owned-inline-20261020-01')
 a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.time();episode_start=datetime.datetime.fromisoformat(a.episode_start).timestamp()if a.episode_start else started
 if len(a.compile_run)not in (0,4):p.error('supply either zero or four --compile-run paths')
 for name in ('run.py','report.py','episode_report.py','control.cpp'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 def compile_policy(item):
  index,(name,flags)=item;target=a.compile_run[index].resolve()if a.compile_run else out/('compile-'+name)
  if not a.compile_run:
   command=[sys.executable,str(HERE.parent/'sha-no-unroll-20261020/run.py'),'--out',str(target),'--source-run',str(a.source_run.resolve()),'--compiler',str(a.compiler.resolve()),*flags,'--compile-only'];log=out/(name+'.log')
   with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
   packed(log.with_suffix('.log.gz'),log.read_bytes());log.unlink()
  clock=json.loads(gzip.decompress((target/'attempt-clock.json.gz').read_bytes()));status='compiled'if(target/'proposal.o.gz').exists()else'compiler_failure'
  return dict(policy=name,flags=flags,raw=str(target),status=status,elapsed_seconds=clock['seconds'],failure=clock['failure'])
 with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,a.jobs))as pool:compiles=list(pool.map(compile_policy,enumerate(POLICIES)))
 # Selection is fixed before timing: prefer preserved private call boundaries,
 # then inline candidates; if all fail, retain the earlier admitted proposal.
 selected=next((r for name in ['private2-selected','private4-selected','inline2-selected','inline2-heuristic']for r in compiles if r['policy']==name and r['status']=='compiled'),None)
 candidate=Path(selected['raw'])if selected else a.fallback_run.resolve()
 plan=dict(compiles=compiles,selected_policy=selected['policy']if selected else'retained inline fallback',candidate_run=str(candidate),source_run=str(a.source_run.resolve()),future_jobs=128,keep='5 percent and 24/32 wins against original and unchanged plus charged 128-job payback',scope='unmodified OpenSSL, original SHA source bodies, same linked command/layout; failed source policies receive no admission or performance credit')
 packed(out/'plan.json.gz',json.dumps(plan,indent=2).encode())
 prefix=dict(ns=int((time.time()-episode_start)*1e9),start_utc=datetime.datetime.fromtimestamp(episode_start,datetime.timezone.utc).isoformat(),end_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='elapsed walltime from first observed episode clock through search/authoring handoff; not CPU time or monetary/token billing')
 packed(out/'search-cost.json.gz',json.dumps(prefix,indent=2).encode())
 command=[sys.executable,str(HERE.parent/'openssl-stream-20261020/run.py'),'--protocol','charged','--out',str(out/'episode'),'--source-run',str(a.source_run.resolve()),'--candidate-run',str(candidate),'--search-cost',str(out/'search-cost.json.gz'),'--report-dir',str(ROOT/'.build/wk-whole-kernel/charged-derived'/out.name)]
 with(out/'episode.log').open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
 packed(out/'episode.log.gz',(out/'episode.log').read_bytes());(out/'episode.log').unlink();packed(out/'clock.json.gz',json.dumps(dict(seconds=time.time()-started,returncode=result.returncode)).encode())
 if result.returncode:raise SystemExit('application episode failed; retain actual output')
 spec=importlib.util.spec_from_file_location('agent_sha_cost_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
if __name__=='__main__':main()
