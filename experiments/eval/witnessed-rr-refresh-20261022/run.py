#!/usr/bin/env python3
"""Refresh the existing private RT-policy reader fixture with the frozen compiler."""
import argparse,csv,gzip,json,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True);state=dict(complete=False,KVM_boots=0,phase='compile-only',runner_pid=__import__('os').getpid());packed(out/'state.json.gz',state)
 old=record(ROOT/'results/wk-witnessed-map-late-binding-20261020-01/compiler-record.json.gz');identity=record(a.compiler/'identity.json.gz');changed=sorted(k for k,v in identity['compiler'].items()if v!=old['compiler'].get(k));plan=dict(function='get_rr_interval_rt',compiler=str(a.compiler.absolute()),selected_run=str(a.selected_run.absolute()),baseline='results/wk-witnessed-map-late-binding-20261020-01',previous_source_key=old['source_key'],compiler_source_key=identity['source_key'],changed_tools=changed,policy_values=[0,1,2,3],canonical_timeslice=25,owned_bytes=16384,baseline_controlled_names=28,denominator=279,scope='unchanged existing read-only owned-map recipe and original initialized sched_rr_timeslice=25;quiescent private policy bytes0..3,no native scheduler state;standard compiled-unit binding and composed IR with global noinline calls;source/pass/verifier unchanged;host checks are diagnostics,no price without KVM');packed(out/'plan.json.gz',plan)
 for n in ['run.py','report.py','audit.py','native-check.cpp','functions.txt','scale.py']:(out/(n+'.gz')).write_bytes(gzip.compress((HERE/n).read_bytes()))
 def command(label,argv):
  r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,argv=list(map(str,argv))));return r
 try:
  result=command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',a.compiler,'--selected-run',a.selected_run,'--functions',HERE/'functions.txt','--owned-map','--compiled-unit-bodies','--compose-ir','--outer-clock','--scale-counts','--compile-only','--work-root',a.work_root]);rows=list(csv.DictReader(gzip.open(out/'untimed/manifest.csv.gz','rt')));assert len(rows)==1 and rows[0]['function']=='get_rr_interval_rt';packed(out/'compiler-results.json.gz',rows);state['compiled']=result.returncode==0 and rows[0]['status']=='ready'
  drivers=out/'untimed/work/drivers'
  for stem in ['native','native-source']:command('host-'+stem,['clang-18','-O2','-c',drivers/(stem+'.bc'),'-o',w/(stem+'.o')]).check_returncode()
  command('host-checker',['clang++-18','-std=c++17','-O2','-Wall','-Wextra','-Werror',HERE/'native-check.cpp',w/'native.o',w/'native-source.o','-o',w/'native-check']).check_returncode();r=command('host-differential',[w/'native-check']);r.check_returncode();(out/'native.csv.gz').write_bytes(gzip.compress(r.stdout));state['native_checked']=20528
  if state['compiled']:
   state.update(phase='KVM paired');packed(out/'state.json.gz',state);r=command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function','get_rr_interval_rt','--scale-counts','--outer-only','--work-root',a.work_root,'--report-dir',out/'paired-report']);child=record(out/'paired/state.json.gz');state.update(KVM_boots=child['KVM_boots'],paired_complete=child['complete'],paired_returncode=r.returncode)
   if child['complete']:
    state.update(phase='KVM CPU scale');packed(out/'state.json.gz',state);r=command('CPU-scale',[sys.executable,HERE/'scale.py','--out',out/'cpu-scale','--source-run',out,'--work-root',a.work_root]);child=record(out/'cpu-scale/state.json.gz');state.update(KVM_boots=state['KVM_boots']+child['KVM_boots'],cpu_complete=child['complete'],cpu_returncode=r.returncode)
  state.update(complete=True,phase='complete')
 except Exception as error:state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():archive.add(entry,arcname='work/'+entry.name)
 if state['complete']:subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
if __name__=='__main__':main()
