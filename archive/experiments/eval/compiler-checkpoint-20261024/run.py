#!/usr/bin/env python3
"""Freeze completed compiler rows from the live census; never launch another census."""
import argparse,csv,gzip,io,json,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',type=Path,default=ROOT/'results/wk-20261024T020345Z');p.add_argument('--baseline',type=Path,default=ROOT/'results/wk-20261021T062848Z');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);started=time.monotonic_ns()
 for name in['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 classifier=ROOT/'tools/eval/whole_image/report.py';code=classifier.read_bytes();(out/'classifier.py.gz').write_bytes(gzip.compress(code));sys.path.insert(0,str(classifier.parent));ns={'__file__':str(classifier),'__name__':'wk_checkpoint_classifier'};exec(compile(code,str(classifier),'exec'),ns)
 source_names=gzip.decompress((a.run/'source-names.gz').read_bytes()).decode().splitlines();canonical={x.split('\t')[0]for x in source_names if x and not x.startswith('{')};inventory=list(csv.DictReader(gzip.open(a.run/'functions.tsv.gz','rt'),delimiter='\t'))
 baseline={}
 with gzip.open(a.baseline/'per-function.jsonl.gz','rt')as f:
  for line in f:
   x=json.loads(line);baseline[x['function']]={k:x.get(k)for k in['function','compiled','compiler_stage','compiler_message','instructions','idiom_candidates']}
 files=sorted((a.run/'rows').glob('*.json.gz'),key=lambda p:int(p.name.split('.')[0]));snapshots=[];incomplete=[]
 for path in files:
  try:x=record(path)
  except (OSError,ValueError,EOFError):incomplete.append(path.name);continue
  old=baseline.get(x['function']);tags=(old or{}).get('idiom_candidates')or[];label='';owner=''
  if not x['compiled']:label=ns['normalize_cause_label'](ns['compiler_cause'](x,x.get('compiler_message',''))[0]);owner=ns['owner'](label,tags)
  snapshots.append(dict(canonical=x['function']in canonical,old=old,new=x,cause=label,owner=owner))
 with gzip.open(out/'rows.jsonl.gz','wt')as f:
  for x in snapshots:f.write(json.dumps(x)+'\n')
 current=record(a.run/'identity.json.gz');previous=record(a.baseline/'identity.json.gz');plan=dict(run=str(a.run.absolute()),baseline=str(a.baseline.absolute()),captured_ns=time.time_ns(),canonical_functions=len(canonical),prepared_functions=len(inventory),generated_support_functions=len({x['function']for x in inventory}-canonical),baseline_functions=len(baseline),baseline_compiled=sum(bool(x['compiled'])for x in baseline.values()),source_key=current['source_key'],baseline_source_key=previous['source_key'],canonical_IR_BTF_equal=all(current['input'][k]==previous['input'][k]for k in['linked-ir.bc','vmlinux.btf']),selected_files=len(files),incomplete_files=incomplete,scope='completion-selected compile checkpoint;canonical functions only in matched delta;generated support functions separate;no new compiler invocation,KVM,verifier verdict,closure count,call price,decision or credit;combined pipeline change,not a single-pass attribution')
 packed(out/'plan.json.gz',plan)
 argv=[sys.executable,'-m','unittest','test_publication_git','test_owned_rows'];q=subprocess.run(argv,cwd=ROOT/'archive/experiments/wk-whole-kernel',capture_output=True);(out/'git-controls.log.gz').write_bytes(gzip.compress(q.stdout+q.stderr));packed(out/'git-controls.json.gz',dict(argv=argv,returncode=q.returncode,scope='host local-Git fixtures and stale-lock controls;no KVM'));q.check_returncode()
 for name in['publication.py','owned_rows.py','test_publication_git.py','test_owned_rows.py']:(out/('git-'+name+'.gz')).write_bytes(gzip.compress((ROOT/'archive/experiments/wk-whole-kernel'/name).read_bytes()))
 packed(out/'clock.json.gz',dict(elapsed_ns=time.monotonic_ns()-started));subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
