"""Read the native/guarded/unbounded resource control without granting coverage."""
from pathlib import Path
import gzip,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import rows,table
from runtime.link.transactions import check_replies
def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());raw=Path(state['raw'])/'resource-control/pair';out=HERE/'resource-control';data=[]
 for arm,name,file in [('native','native','native-resource.csv'),('compiled','original','resource-0.csv'),('compiled','guarded64','resource-1.csv'),('compiled','unbounded','resource-2.csv'),('compiled','native-restored','resource-3.csv')]:
  r=rows(raw/arm/(file+'.gz'))[0];assert r['data_ok']=='1'and r['remaining_region_vmas']=='0'
  assert int(r['pages'])==int(r['configured_map_limit'])+128
  if name=='unbounded':assert r['errno']=='12'and int(r['completed'])<int(r['pages'])and int(r['final_vmas_before_unmap'])>=int(r['configured_map_limit'])
  else:assert r['errno']=='0'and r['completed']==r['pages']
  if name=='guarded64':assert int(r['final_vmas_before_unmap'])<=64
  data.append(dict(arm=arm,variant=name,**r))
 assert len({r['configured_map_limit']for r in data})==1
 table(out,'resources',data)
 requests=[json.loads(r)for r in gzip.decompress((raw/'session-0-requests.jsonl.gz').read_bytes()).splitlines()];replies=[json.loads(r)for r in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 check=check_replies(requests,replies,require_bindings=True);assert not check['active'];table(out,'commands',[dict(command=i,request=json.dumps(q),reply=json.dumps(r))for i,(q,r)in enumerate(zip(requests,replies))])
 words=rows(raw/'compiled/session-0/entry-bytes.csv.gz');assert words and all(r['matched']=='1'for r in words)
 native={(r['word0'],r['word1'])for r in words if r['target']=='0'};assert len(native)==1 and words[-1]['target']=='0'
 for r in words:
  if int(r['target']):
   w=int(r['word0']).to_bytes(8,'little');assert w[0]==0xe9 and int(r['trace_address'])+5+int.from_bytes(w[1:5],'little',signed=True)==int(r['target'])
 table(out,'entry-bytes',words);counts=rows(raw/'compiled/session-0/call-counts.csv.gz');table(out,'call-counts',counts);assert sum(int(r['calls'])for r in counts)>0
 loads=[]
 for p in sorted((raw/'compiled/session-0').glob('candidate*.load-attempts.csv.gz')):
  for r in rows(p):assert r['load_rc']=='0';loads.append(dict(file=p.name,**r))
 assert len(loads)==3;table(out,'loads',loads)
 table(out,'progress',[dict(stage='complete functional-negative control',KVM_boots=2,complete_source_object_loads=3,accepted_policies=2,functionally_rejected_policies=1,compiled_entry_calls=sum(int(r['calls'])for r in counts),declared_positive_differentials=3,new_linked_names=0)])
 (out/'analysis.md').write_text('# A verifier-admitted resource policy fails its application control\n\nRaw: `'+str(raw.parent.relative_to(ROOT))+'/`. Two actual KVM boots use the unchanged image/configuration/limits ofthe primary study. Native,original andkept cap64 allcomplete65,658 ordinary page-protection pairs withthe same successful output;an intentionally unbounded readonly policy loads successfully butreturns **ENOMEM after65,518 pairs**,with65,531 /proc/maps lines atfailure. Configured max_map_count stays65,530 inall5 client executions;it isnot lowered toforce rejection. Guarded code retains64 map lines here,native/original13. These observed line counts are not assumed equal tothe internal mm->map_count. [Actual resource records](resources.csv),[three real object admissions](loads.csv),[all commands](commands.csv).\n\nAll5 clients preserve their data andmunmap the full region with0 remaining region VMAs. Original andguarded positive outputs match separately booted native;the deliberately bad output isretained as a **functional rejection**,not a verifier denial. Native code restores before the final successful workload. [Entry words/decoded direct jumps](entry-bytes.csv),[actual compiled calls](call-counts.csv). Counters are aggregate across all3 compiled copies,not per-policy orper-timer attribution.\n\nThis supports the guard’s bounded resource purpose andthe need forapplication validation after bytecode admission. It proves no general state inverse:the workload itself frees fragmented mappings before code restore. No new coverage count,application timing,per-process selection,safety proof orverifier-budget change follows. The [primary agent loop](../analysis.md) remains8 boots/42,080 crypto jobs;these2 boots and5 resource clients are a separate negative control.\n')
 (raw.parent/'resource_report.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));print(json.dumps(data),flush=True)
if __name__=='__main__':main()
