"""Extract the measured pipe frontier and native application control."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics,subprocess,sys,tarfile,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measurement import table

def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--raw',type=Path);parser.add_argument('--out',type=Path,default=HERE);parser.add_argument('--replay',action='store_true');args=parser.parse_args()
 raw=args.raw or Path(json.loads((ROOT/'.build/wk-whole-kernel/agent-pipe-current.json').read_text())['raw']);out=args.out;out.mkdir(parents=True,exist_ok=True)
 def native_bytes(directory,name):
  path=directory/(name+'.gz')
  if path.exists() and not args.replay:return gzip.decompress(path.read_bytes())
  with tarfile.open(directory.with_name(directory.name+'-output.tar.gz')) as archive:return archive.extractfile('./'+name).read()
 native=[];pairs=[];summary=[]
 for boot in [0,1]:
  directory=raw/'native-headroom'/f'native-{boot}';current={}
  jobs=list(csv.reader(io.StringIO(native_bytes(directory,'jobs.csv').decode())))
  assert len(jobs)==52 and all(rc=='0' for _,_,rc in jobs)
  for pair,size,rc in jobs:
   p=directory/f'pair-{pair}-{size}-pipe.csv.gz'
   row=next(csv.DictReader(io.StringIO(native_bytes(directory,f'pair-{pair}-{size}-pipe.csv').decode())))
   assert row['clock']=='CLOCK_MONOTONIC' and row['capacity']==size
   assert row['producer_rc']==row['cmp_rc']=='0' and row['parent_pipe_fds_closed']=='2'
   assert row['pipe_max_before']==row['pipe_max_after']=='1048576'
   assert row['stream_bytes']=='8388608'
   row=dict(boot=boot,pair=int(pair),warmup=int(pair)<2,**row)
   native.append(row);current[int(pair),int(size)]=int(row['elapsed_ns'])
  for pair in range(2,26):
   a,b=[current[pair,size] for size in [65536,1048576]]
   pairs.append(dict(boot=boot,pair=pair,native_64K_ns=a,native_1M_ns=b,gain=1-b/a,meets_5pct=(1-b/a)>=.05))
  chosen=[p for p in pairs if p['boot']==boot]
  summary.append(dict(boot=boot,jobs=52,measured_pairs=24,native_64K_ns_median=statistics.median([x['native_64K_ns'] for x in chosen]),native_1M_ns_median=statistics.median([x['native_1M_ns'] for x in chosen]),median_paired_gain=statistics.median([x['gain'] for x in chosen]),wins_5pct=sum(x['meets_5pct'] for x in chosen),clock='CLOCK_MONOTONIC',scope='native-only capacity tuning;not live replacement benefit'))
 table(out,'native-jobs',native);table(out,'native-pairs',pairs);table(out,'native-summary',summary)
 verdicts=[];subprograms=[]
 for label in ['verified','composed','mutex-composed']:
  for row in read(raw/label/'verified.json.gz'):
   v=row['verdict'];verdicts.append(dict(cohort=label,id=row['id'],function=row['function'],compiled=row['ready'],own_body=v.get('own_body_verdict','not_checked'),complete_load=v.get('load_verification','not_checked'),first_stop=v.get('load_verifier_message',''),failed_subprogram=v.get('failed_subprogram',''),linked=0))
   for sub in v.get('subprogram_verdicts',[]):subprograms.append(dict(cohort=label,id=row['id'],function=sub.get('function',''),raw_function=sub.get('raw_function',''),subprogram=sub.get('subprogram',''),verdict=sub.get('verdict',''),message=sub.get('message',''),instruction=sub.get('instruction','')))
 table(out,'verdicts',verdicts);table(out,'subprograms',subprograms)
 providers=[]
 for row in read(raw/'providers/compiled.json.gz'):
  providers.append(dict(id=row['id'],function=row['function'],compiled=row['ready'],stage=row['stage'],first_stop=row.get('diagnostic','').splitlines()[0] if row.get('diagnostic') else'',source=row['source_c'],configured_command=row['source_command']))
 table(out,'providers',providers)
 table(out,'classes',[
  dict(cohort='before composition',cause='dependency not compiled',original_functions=1,variants=2,owner='WK composition',detail='capable first;__wake_up also undefined'),
  dict(cohort='composed',cause='native pointee restriction',original_functions=1,variants=2,owner='V;WK measurement',detail='pipe_fcntl instruction23 mutex_lock arg0 struct mutex'),
  dict(cohort='source provider diagnostic',cause='source/native FUNC_PROTO ABI mismatch',original_functions=1,variants=1,owner='P',detail='capable component retains ns_capable_common _printk path;retained canonical capable body compiles instead'),
  dict(cohort='mutex-composed',cause='reference/trust obligation',original_functions=1,variants=2,owner='U/V;WK measurement',detail='pipe_fcntl instruction23: private_data remains scalar;typed mutex pointer required'),
  dict(cohort='composed',cause='inline asm',original_functions=0,variants=0,owner='P',detail='not first stop'),
  dict(cohort='composed',cause='unimplemented opcode',original_functions=0,variants=0,owner='U',detail='not first stop'),
  dict(cohort='composed',cause='dependency not compiled',original_functions=0,variants=0,owner='WK',detail='actual capable/__wake_up bodies supplied;next verifier stop remains')])
 table(out,'blocking-callees',[dict(callee=n,original_functions_blocked=1,variants_blocked=2,first_visible=n=='capable',after_composition='advanced to mutex_lock instruction23') for n in ['capable','__wake_up']])
 table(out,'progress',[dict(raw=str(raw.relative_to(ROOT)),real_KVM_boots=5,compiled_variants=8,own_admitted_variants=2,complete_loads=2,new_links=0,native_application_jobs=104,compiled_policy_application_jobs=0,provider_source_compiles=2,provider_source_ready=1,canonical_capable_reused=1,status='partial;real mutex bodies still reject scalar private_data at caller instruction23;full agent loop unaccepted')])
 if args.replay:
  (out/'controls.csv').write_bytes(gzip.decompress((raw/'controls.csv.gz').read_bytes()))
  (out/'tools.csv').write_bytes(gzip.decompress((raw/'tools.csv.gz').read_bytes()))
  return
 result=subprocess.run(['python3','-m','unittest','experiments/wk-whole-kernel/test_per_function_native.py','runtime/test_source_declared_environment.py'],cwd=ROOT,env=dict(__import__('os').environ,PYTHONPATH=str(ROOT/'experiments/wk-whole-kernel')),capture_output=True)
 (raw/'root-filter-controls.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=result.returncode,argv=result.args)).encode()+b'\n'+result.stdout+result.stderr,mtime=0));result.check_returncode()
 table(out,'controls',[dict(check='quoted/mixed native-root filtering plus source environment controls',rc=result.returncode,detail=(result.stdout+result.stderr).decode().strip())])
 print(json.dumps(dict(native=summary,verdicts=verdicts)),flush=True)
if __name__=='__main__':main()
