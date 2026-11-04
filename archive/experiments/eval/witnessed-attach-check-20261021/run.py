#!/usr/bin/env python3
"""Try one already closure-admitted pure body through the existing linked fixture."""
import argparse,csv,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];FUNCTION='bpf_prog_load_check_attach'
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--after-run',type=Path);p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();state=dict(complete=False,phase='compile',KVM_boots=0,compiled=False,paired_complete=False);packed(out/'state.json.gz',state)
 packed(out/'plan.json.gz',dict(function=FUNCTION,selected_before_run_ns=time.time_ns(),compiler=str(a.compiler.resolve()),baseline_priced=20,denominator=279,prior_stop='bind-prototype: incompatible logical source prototype',prior_source='archive/experiments/eval/witnessed-pure-20261020/results.csv',whole_image_source='results/wk-20261021T030949Z',whole_image_own_admitted=True,whole_image_closure_complete=True,whole_image_instructions=113,scope='same unmodified canonical Linux body; existing pure fixture and standard compiled-unit linking/prepared-IR composition; new selected call boundary, no compiler idiom/verifier fix; no single-commit attribution'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  began=time.monotonic();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,seconds=time.monotonic()-began,argv=list(map(str,argv))));return r.returncode
 try:
  names=out/'functions.txt';names.write_text(FUNCTION+'\n');rc=command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',a.compiler.resolve(),'--functions',names,'--work-root',a.work_root.resolve(),'--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts'])
  manifest=out/'untimed/manifest.csv.gz'
  if manifest.exists():
   with gzip.open(manifest,'rt')as stream:rows=list(csv.DictReader(stream))
   packed(out/'compiler-results.json.gz',rows);state['compiled']=rc==0 and len(rows)==1 and rows[0]['status']=='ready'
  state.update(phase='waiting for preceding timed trial',compiler_returncode=rc);packed(out/'state.json.gz',state)
  if state['compiled']:
   if a.after_run:
    while True:
     prior=json.loads(gzip.decompress((a.after_run/'state.json.gz').read_bytes()))
     if prior.get('complete')or prior.get('phase')=='stopped':break
     time.sleep(5)
   state['phase']='paired';packed(out/'state.json.gz',state);rc=command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function',FUNCTION,'--scale-counts','--outer-only','--report-dir',ROOT/'.build/wk-whole-kernel/attach-check-child'/out.name]);path=out/'paired/state.json.gz';child=json.loads(gzip.decompress(path.read_bytes()))if path.exists()else{};state.update(paired_returncode=rc,KVM_boots=child.get('KVM_boots',0),paired_complete=child.get('complete',False))
  state.update(complete=True,phase='reported all outcomes')
 except Exception as error:state.update(error=str(error),phase='stopped')
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started));argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
