"""Replay MONOTONIC graph endpoints and real memory application controls."""
from pathlib import Path
import argparse,csv,gzip,hashlib,io,json,statistics,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table,rows,report as common_report
from runtime.link.kernel_trace import report_switch_trace

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--raw',type=Path);parser.add_argument('--work',type=Path);parser.add_argument('--out',type=Path,default=HERE);parser.add_argument('--identity');args=parser.parse_args()
 if args.raw is None:
  s=json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').read_text());raw,work=Path(s['raw']),Path(s['build'])
 else:raw,work=args.raw,args.work
 identity=args.identity or str(raw.relative_to(ROOT));out=args.out;out.mkdir(parents=True,exist_ok=True);view=work/'price-view';(view/'kvm').mkdir(parents=True,exist_ok=True)
 for name in ['native-before','counted','priced','native-after']:
  p=view/'kvm'/name
  if not p.exists():p.symlink_to(raw/'kvm'/name,target_is_directory=True)
 if not (view/'consumed-inputs.zip').exists():(view/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
 common=common_report(view,out)
 events=[];spans=[];groups=[];decoder=[]
 for label in ['traced-ns-0','traced-ns-1']:
  boot=raw/'kvm'/label;decoded=work/'decoded'/label;decoded.mkdir(parents=True,exist_ok=True)
  for short,source in [('entry-format','graph-entry-format'),('return-format','graph-return-format')]: (decoded/short).write_bytes(gzip.decompress((boot/(source+'.gz')).read_bytes()))
  local=[]
  for cpu in range(4):
   binary=decoded/f'cpu{cpu}.bin';binary.write_bytes(gzip.decompress((boot/f'trace-cpu{cpu}.bin.gz').read_bytes()));dest=decoded/f'cpu{cpu}.csv'
   argv=[str(work/'decode'),str(decoded/'entry-format'),str(decoded/'return-format'),str(binary),str(cpu),'4096',str(dest)]
   result=subprocess.run(argv,capture_output=True);decoder.append(dict(boot=label,cpu=cpu,rc=result.returncode,stderr=result.stderr.decode()));result.check_returncode()
   local+=list(csv.DictReader(dest.open()))
  a,g,c=report_switch_trace(boot,local)
  events.extend(dict(boot=label,**x) for x in local);spans.extend(dict(boot=label,**x)for x in a)
  by={x['command']:x for x in c}
  for x in g:
   command=by[x['command']];groups.append(dict(boot=label,**x,API_wall_ns=command['elapsed_ns'],pid='matched by complete command interval;not stack-unwind attribution'))
  assert len(g)==20
 table(out,'raw-events',events);table(out,'kernel-spans',spans);table(out,'stopper-overlap',groups);table(out,'decoder',decoder)
 summary=[]
 for label in ['traced-ns-0','traced-ns-1']:
  pop=[x for x in groups if x['boot']==label]
  for operation in ['link','unlink']:
   current=[x for x in pop if x['operation']==operation]
   for metric in ['stop_machine_ns','common_stopper_residence_ns','API_wall_ns']:
    values=[int(x[metric])for x in current]
    summary.append(dict(boot=label,operation=operation,metric=metric,samples=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),clock='CLOCK_MONOTONIC',scope=current[0]['scope'] if metric=='common_stopper_residence_ns'else'instrumented cold call or complete API wall;not a binding-only price'))
 table(out,'trace-costs',summary)
 boots=[];cases=[];access=[];cleanup=[];entry=[];loads=[];engagement=[];jobs=[]
 successful=['traced-v2','native-before','counted','priced','native-after','traced-ns-0','traced-ns-1']
 for label in ['traced','traced-stock',*successful]:
  boot=raw/'kvm'/label;code=gzip.decompress((boot/'launch.rc.gz').read_bytes()).decode().strip();cmd=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(boot=label,launch_rc=code,image_sha256=cmd['image_sha256'],cpus=4,memory_MiB=4096,measured_jobs=100 if label in successful else 0,scope='stock tracing diagnostics'if label.startswith('traced')else'native/compiled matched controls'))
  if label not in successful:continue
  local=rows(boot/'measurement-jobs.csv.gz');assert len(local)==100
  for job in local:
   tag=dict(boot=label,job=job['job'],round=job['round'],phase=job['phase'],variant=job['variant'],linked=job['linked'],warmup=job['warmup'])
   prefix=boot/('job-'+job['job']);c=rows(Path(str(prefix)+'-crypto.csv.gz'))[0];a=rows(Path(str(prefix)+'-access.csv.gz'));f=rows(Path(str(prefix)+'-cleanup.csv.gz'))[0]
   assert job['clock']=='CLOCK_MONOTONIC'and int(job['begin_ns'])<=int(c['begin_ns'])<int(c['end_ns'])<=int(job['end_ns'])
   assert c['mode']=='explicit-unlock'and c['data_ok']=='1'and c['updates']=='4096'and c['warm_updates']=='512'and c['cow_checks']=='2'and c['authentication_refusals']=='1'and c['counter']=='4608'and c['locked_kb']=='0'
   assert len(a)==3 and all(x['passed']=='1'for x in a)
   assert all(f[k]=='1'for k in ['data_ok','allocations_freed','unlock_zeroed'])and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'
   cases.append(dict(**tag,**c));access.extend(dict(**tag,**x)for x in a);cleanup.append(dict(**tag,**f));jobs.append(dict(boot=label,**job))
  if label.startswith('native'):continue
  words=rows(boot/'server/entry-bytes.csv.gz');assert words[-1]['target']=='0';native={(r['word0'],r['word1'])for r in words if r['target']=='0'};assert len(native)==1
  for word in words:
   assert word['matched']=='1'
   if int(word['target']):
    data=int(word['word0']).to_bytes(8,'little');assert data[0]==0xe9 and int(word['trace_address'])+5+int.from_bytes(data[1:5],'little',signed=True)==int(word['target'])
    exports=rows(boot/'server'/(Path(word['dump_prefix']).name+'.exports.csv.gz'));assert any(x['function']=='is_mergeable_anon_vma'and x['address']==word['target']for x in exports)
   entry.append(dict(boot=label,**word))
  for p in (boot/'server').glob('*.load-attempts.csv.gz'):
   for x in rows(p):assert x['load_rc']=='0';loads.append(dict(boot=label,file=p.name,**x))
 counted=raw/'kvm/counted';hits={}
 for x in rows(counted/'server/call-counts-pid.csv.gz'):hits[int(x['tgid'])]=hits.get(int(x['tgid']),0)+int(x['calls'])
 for c in [x for x in cases if x['boot']=='counted']:
  n=hits.get(int(c['pid']),0);assert (n>0)==(c['linked']=='1');engagement.append(dict(job=c['job'],variant=c['variant'],linked=c['linked'],pid=c['pid'],calls=n,scope='actual primary TGID/job lifetime;not just inner timer'))
 table(out,'boots',boots);table(out,'crypto-cases',cases);table(out,'crypto-access',access);table(out,'crypto-cleanup',cleanup);table(out,'entry-bytes',entry);table(out,'loads',loads);table(out,'engagement',engagement)
 contrasts=[]
 for label in successful:
  for round in range(4):
   pop=[r for r in jobs if r['boot']==label and r['round']==str(round) and r['warmup']=='0'];data={v:[int(r['elapsed_ns'])for r in pop if r['variant']==v]for v in ['native','original','proposal']}
   for i,value in enumerate(data['proposal']):
    reference=min(data['native'][i::4]);original=data['original'][i]
    contrasts.append(dict(boot=label,round=round,sample=i,native_ns=reference,original_ns=original,proposal_ns=value,gain=1-value/min(reference,original),clock='CLOCK_MONOTONIC',scope='full real-library client job;traced/counting arms not used for pricing'))
 table(out,'application-pairs',contrasts)
 table(out,'application-summary',[dict(boot=label,paired_jobs=16,median_gain=statistics.median(x['gain']for x in contrasts if x['boot']==label),wins_5pct=sum(x['gain']>=.05 for x in contrasts if x['boot']==label),scope='priced' if label=='priced'else'control;not policy price')for label in successful])
 table(out,'diagnostics',[dict(attempt='traced',kind='KVM tracer setup refusal',detail='entry_switch/native publication routines absent from actual traceable-function list',rc=111),dict(attempt='traced-stock',kind='KVM tracer setup refusal',detail='function_graph options must follow selecting current_tracer',rc=115),dict(attempt='traced-v2',kind='host clock reconstruction refusal',detail='pretty duration uses trace_clock_local;separate mono event endpoints required',rc='reader refusal')])
 table(out,'progress',[dict(raw=identity,real_KVM_boots=9,completed_workload_boots=7,setup_refused_boots=2,real_crypto_jobs=len(cases),raw_endpoint_traced_boots=2,command_associated_stop_machine_spans=len(groups),new_links=0,status='matched cold events andapp control complete;binding-only cost/whole uninstrumented pause/per-process memory route remain open')])
 for p in out.glob('*.csv'):
  assert p.stat().st_size<=1_000_000
  if args.raw is None:(raw/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
 if args.raw is None:(raw/'reader-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));(raw/'kernel-reader-source.py.gz').write_bytes(gzip.compress((ROOT/'runtime/link/kernel_trace.py').read_bytes(),mtime=0))
 print(json.dumps(dict(crypto_jobs=len(cases),trace_costs=summary,common=common)),flush=True)
if __name__=='__main__':main()
