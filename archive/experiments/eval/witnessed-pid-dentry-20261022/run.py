#!/usr/bin/env python3
"""Compile and price the unchanged proc-dentry predicate on private source-layout graphs."""
import argparse,csv,gzip,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];FUNCTION='pid_delete_dentry'
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);p.add_argument('--resume-intake',action='store_true');a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute()
 if not a.resume_intake:
  out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);(out/'work').symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root)),target_is_directory=True)
 else:assert(out/'layout-source.bc.gz').exists()
 (out/'rq2-baseline-results.csv.gz').write_bytes(gzip.compress((HERE.parent/'rq2-current-20261021/results.csv').read_bytes()))
 work=out/'work';state=dict(complete=False,compiled=False,paired_complete=False,cpu_complete=False,native_checked=0,KVM_boots=0,phase='source and fixture',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 packed(out/'plan.json.gz',dict(function=FUNCTION,compiler=str(a.compiler.absolute()),selected_before_run_ns=time.time_ns(),baseline_controlled_names=len({row['function']for row in csv.DictReader(gzip.open(out/'rq2-baseline-results.csv.gz','rt'))if row['kind']=='controlled_per_call'}),denominator=279,dentry_bytes=192,proc_inode_bytes=576,PID_bytes=128,graph_copies=2,opaque_task_identity_bytes=16,input_classes=8,scope='unchanged canonical predicate,complete private source-layout dentries/proc inodes/PIDs;two root choices,empty/nonempty tasks[PIDTYPE_PID].first;non-null identities never dereferenced;proc_pid_evict_inode provides canonical layout definitions only and is removed before measured emission;no live procfs or PID lifecycle claim;recipe,loop,test API and accounting costs included;source/compiler passes/verifier unchanged'))
 for name in ['run.py','report.py','audit.py','native-check.cpp','scale.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 (out/'proc_dentry.h.gz').write_bytes(gzip.compress((HERE.parent/'witnessed-pure-20261020/proc_dentry.h').read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();result=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));packed(out/(label+'.json.gz'),dict(returncode=result.returncode,elapsed_ns=time.monotonic_ns()-before,argv=list(map(str,argv))));return result
 try:
  if not(out/'layout-source.bc.gz').exists():
   tool=work/'units';tool.write_bytes((a.compiler/'units').read_bytes()if(a.compiler/'units').is_file()else gzip.decompress((a.compiler/'compiler/units.gz').read_bytes()));tool.chmod(0o755)
   command('source-selection',[tool,'--input','/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc','--out',work/'selected','--select-function='+FUNCTION+',proc_pid_evict_inode']).check_returncode();ids=list(csv.DictReader((work/'selected/functions-0.tsv').open(),delimiter='\t'));assert {r['function']for r in ids}=={FUNCTION,'proc_pid_evict_inode'}
   selected={r['function']:work/'selected'/(r['id']+'.bc')for r in ids};(out/'source-raw.bc.gz').write_bytes(gzip.compress(selected[FUNCTION].read_bytes()));command('link-layout',['llvm-link-18',*selected.values(),'-o',work/'with-layout.bc']).check_returncode();(out/'layout-source.bc.gz').write_bytes(gzip.compress((work/'with-layout.bc').read_bytes()))
  sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
  abi=work/'export_abi';abi.write_bytes(retained_work_members(ROOT/'results/wk-witnessed-pure-20261020-16',{'export_abi'})['export_abi']);abi.chmod(0o755);(work/'layout-source.bc').write_bytes(gzip.decompress((out/'layout-source.bc.gz').read_bytes()));command('source-abi',[abi,work/'layout-source.bc',work/'source-abi.bc']).check_returncode();(out/'source-abi.bc.gz').write_bytes(gzip.compress((work/'source-abi.bc').read_bytes()));names=work/'functions.txt';names.write_text(FUNCTION+'\n')
  state.update(phase='compile');packed(out/'state.json.gz',state);result=command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',a.compiler,'--functions',names,'--source-ir',out/'source-abi.bc.gz','--pid-dentry','--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts','--work-root',a.work_root]);rows=list(csv.DictReader(gzip.open(out/'untimed/manifest.csv.gz','rt')));packed(out/'compiler-results.json.gz',rows);state['compiled']=result.returncode==0 and len(rows)==1 and rows[0]['status']=='ready'
  drivers=out/'untimed/work/drivers'
  if rows and rows[0]['status']!='harness_stop':
   for stem in ['native','native-source']:command('host-'+stem,['clang-18','-O2','-c',drivers/(stem+'.bc'),'-o',work/(stem+'.o')]).check_returncode()
   command('host-checker',['clang++-18','-std=c++17','-O2','-Wall','-Wextra','-Werror',HERE/'native-check.cpp',work/'native.o',work/'native-source.o','-o',work/'native-check']).check_returncode();checked=command('host-differential',[work/'native-check']);checked.check_returncode();(out/'native.csv.gz').write_bytes(gzip.compress(checked.stdout));state['native_checked']=20480
  if state['compiled']:
   state.update(phase='paired KVM');packed(out/'state.json.gz',state);result=command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function',FUNCTION,'--scale-counts','--outer-only','--work-root',a.work_root,'--report-dir',out/'paired-report']);child=record(out/'paired/state.json.gz');state.update(KVM_boots=child['KVM_boots'],paired_complete=child['complete'],paired_returncode=result.returncode)
   if child.get('error'):state['error']=child['error']
   if child['complete']:
    state.update(phase='CPU-scale KVM');packed(out/'state.json.gz',state);result=command('CPU-scale',[sys.executable,HERE/'scale.py','--out',out/'cpu-scale','--source-run',out,'--work-root',a.work_root]);child=record(out/'cpu-scale/state.json.gz');state.update(KVM_boots=state['KVM_boots']+child['KVM_boots'],cpu_complete=child['complete'])
    if child.get('error'):state['error']=child['error']
  state.update(complete=True,phase='reported actual outcomes')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in work.iterdir():archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
 if state['native_checked']:
  subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if state['native_checked']:
  subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
  subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
