#!/usr/bin/env python3
"""Measure original ChaCha on private state; retain every compiler/verifier stop."""
import argparse,csv,gzip,json,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);p.add_argument('--resume-source',action='store_true');a=p.parse_args();out=a.out.absolute();started=time.monotonic_ns()
 if not a.resume_source:
  a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);(out/'work').symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root)),target_is_directory=True)
 else:assert(out/'selected-source.bc.gz').exists()
 work=out/'work';compiler=a.compiler.absolute();state=dict(complete=False,KVM_boots=0,compiled=False,native_checked=0,paired_complete=False,phase='preparation',runner_pid=__import__('os').getpid());packed(out/'state.json.gz',state)
 packed(out/'plan.json.gz',dict(function='chacha_permute',compiler=str(compiler),controlled_baseline=27,denominator=279,state_bytes=64,round_classes=[0,8,12,20],selected_before_run_ns=time.time_ns(),source_preflight=a.resume_source,scope='unchanged canonical source;private64-byte state;valid rounds;new measurement recipe only;full existing compiler passes and verifier budgets;no application/agent-profit claim;body/source ABI still checked before execution'))
 for name in ['run.py','report.py','native-check.cpp','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,elapsed_ns=time.monotonic_ns()-before,argv=list(map(str,argv))));return r
 try:
  tool=work/'units'
  if not tool.exists():
   tool.write_bytes((compiler/'units').read_bytes()if(compiler/'units').is_file()else gzip.decompress((compiler/'compiler/units.gz').read_bytes()));tool.chmod(0o755)
  selected=work/'selected-executed';command('source-extraction',[tool,'--input','/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc','--out',selected,'--select-function=chacha_permute']).check_returncode();bodies=list(selected.glob('*.bc'));assert len(bodies)==1
  if(out/'selected-source.bc.gz').exists():assert gzip.decompress((out/'selected-source.bc.gz').read_bytes())==bodies[0].read_bytes()
  (out/'selected-source.bc.gz').write_bytes(gzip.compress(bodies[0].read_bytes()))
  sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
  abi=work/'export_abi';abi.write_bytes(retained_work_members(ROOT/'results/wk-witnessed-pure-20261020-16',{'export_abi'})['export_abi']);abi.chmod(0o755);command('source-abi',[abi,bodies[0],work/'source-abi.bc']).check_returncode();(out/'source-abi.bc.gz').write_bytes(gzip.compress((work/'source-abi.bc').read_bytes()));names=work/'functions.txt';names.write_text('chacha_permute\n')
  state.update(phase='compilation');packed(out/'state.json.gz',state)
  result=command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',compiler,'--functions',names,'--source-ir',out/'source-abi.bc.gz','--chacha','--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts','--work-root',a.work_root]);manifest=out/'untimed/manifest.csv.gz';rows=list(csv.DictReader(gzip.open(manifest,'rt')))if manifest.exists()else[];packed(out/'compiler-results.json.gz',rows);state['compiled']=result.returncode==0 and len(rows)==1 and rows[0]['status']=='ready'
  drivers=out/'untimed/work/drivers'
  if(drivers/'native.bc').exists()and rows and rows[0]['status']!='harness_stop':
   for stem in ['native','native-source']:command('host-'+stem,['clang-18','-O2','-c',drivers/(stem+'.bc'),'-o',work/(stem+'.o')]).check_returncode()
   command('host-checker',['clang++-18','-std=c++17','-O2','-Wall','-Wextra','-Werror',HERE/'native-check.cpp',work/'native.o',work/'native-source.o','-o',work/'native-check']).check_returncode();checked=command('host-differential',[work/'native-check']);checked.check_returncode();(out/'native.csv.gz').write_bytes(gzip.compress(checked.stdout));native=next(csv.DictReader(checked.stdout.decode().splitlines()));assert int(native['checked_requests'])==20480 and int(native['source_calls'])==348160;state['native_checked']=20480
  if state['compiled']:
   state.update(phase='KVM paired');packed(out/'state.json.gz',state)
   result=command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function','chacha_permute','--scale-counts','--outer-only','--work-root',a.work_root,'--report-dir',out/'paired-report']);child=record(out/'paired/state.json.gz')if(out/'paired/state.json.gz').exists()else{};state.update(KVM_boots=child.get('KVM_boots',0),paired_complete=child.get('complete',False),paired_returncode=result.returncode)
   if child.get('error'):state['error']=child['error']
  state.update(complete=True,phase='reported outcomes')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in work.iterdir():archive.add(entry,arcname='work/'+entry.name)
  log=out/'paired/copy-1/older-verifier.log.gz'
  if state['complete']and state['compiled']and not state['paired_complete']and log.exists()and gzip.decompress(log.read_bytes()).splitlines()[0]==b'only read is supported':subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
  subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if state['phase']=='stopped':raise SystemExit(1)
if __name__=='__main__':main()
