from pathlib import Path
import collections,csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-entry-contract-refresh-20261023';out=r/'experiments/p-asm-files/entry-contract-refresh-20261023'
m=json.load(open(raw/'measurement-summary.json'));cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):
 rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
assert m['body_gains']==['stack_map_get_next_key'] and m['whole_image_gains']==['stack_map_get_next_key'] and not m['body_losses'] and not m['whole_image_losses']
for title,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image',title,m['metrics']['retained'][key],m['metrics']['after'][key])
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; current generic compiler, no new lowering rule')
for arm in ['before','after']:
 for key,value in m['metrics'][arm].items():
  if isinstance(value,int):add('cohort_'+arm,key,'',value)
 for key,value in m['metrics'][arm]['stops'].items():add('first_stop_'+arm,key,'',value)
 q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M);assert q
 add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses')
initial=json.load(open(raw/'initial-rows.json'));names={x['function']for x in initial}
for key,count in collections.Counter(x.get('load_verifier_class')or x.get('verifier_class')for x in initial).items():add('selected_source_closed_entries',key,'',count)
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};changed=0;movements=0
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];ident=str(a['id']);paths=[raw/arm/'load-objects'/(ident+'.o.gz')for arm in ['before','after']];data=[gzip.decompress(p.read_bytes())if p.exists()else None for p in paths];different=data[0]!=data[1];changed+=different
 detail=dict(id=a['id'],ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_body=b.get('own_body_verdict'),after_body=a.get('own_body_verdict'))
 add('paired_root',n,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(detail,separators=(',',':')))
 if n in names and stop(a)!=stop(b):movements+=1;add('changed_target_diagnostic',n,stop(b),stop(a))
add('cohort','changed_ELFs','',changed);add('cohort','changed_target_diagnostics','',movements)
add('compiler_behavior','stack_map_get_next_key','','source object and argument ABI retained','Old root erased the key into a scalar packet and left an unsized map argument; current generic pipeline keeps the three source pointer roles, four-byte output extent and numeric iterator induction')
add('compiler_behavior','installed_units','',115,'Rebuild from symbol-selected source, then relink all affected source-complete roots and previously admitted ancestors; no loss of retained body or closure evidence')
for x in json.load(open(raw/'graph-stack-map-summary.json')):
 assert x['rc']==0 and x['cases']==512 and x['object_bytes']==488 and x['return_and_all_bytes_equal']
 add('native_eBPF_KVM_comparison',x['function'],'',x['cases'],json.dumps(x,separators=(',',':')))
add('native_eBPF_KVM_comparison','total_inputs','',4096,'Separate native #10 and eBPF #6 guests; original native function unchanged by llvm-diff; return and all 488 object bytes match, private pointer slots normalized; bounded differential checks, not a proof')
add('execution_inputs','coverage','','NULL and non-NULL keys; empty, dense, alternating and sparse buckets','512 cases per layout; bucket counts 0..16; existing, missing and out-of-range keys including UINT32_MAX; initialized next-key output; no source-body replacement')
table={x['function']:int(x['id'])for x in csv.DictReader(open(raw.resolve().parent/'originals/functions-0.tsv'),delimiter='\t')}
different=sum(table[x['function']]!=x['id']for x in initial)
add('preparation','different_source_and_image_IDs','',different,'Initial extraction succeeded but the image-ID filename assertion failed before compilation; source paths now come from extractor symbol names, while linker paths retain image IDs; no failed-setup execution credit')
assert not json.load(open(raw/'source-drift.json'))
add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM 18.1.3; BPF v3; frozen installed compiler dependencies match delivered source; no new C++ rule')
add('kernel','admission','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no budget change; upstream-stock admission remains open')
add('kernel','execution','','Linux 7.1.8 #6','Actual KVM; recompile unbound source against execution image BTF; no numeric binding edits')
add('publication','status','','blocked','Existing empty .git/index.lock inode 2360920 since 2026-10-21; owner already asked; no lock removed or other lane staged')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +1 admitted body/+1 complete closure, reaching 3,417 bodies/3,247 complete closures (15,341/20,965 compiled).** Rebuilding 115 argument-refused roots with the existing generic source-ABI and loop lowering, then 165 paired relinks and 115 fresh KVM admissions, admits `stack_map_get_next_key` with no losses; five other roots reach later memory checks. Its 4,096 separate native/eBPF KVM comparisons match returns and all 488 observed object bytes. Source units are selected by symbol names because source/image numeric IDs differ; the initial preparation failure has no execution credit. No new lowering rule or verifier change. Admission uses #10 with its existing extensions/limit, execution #6; upstream-stock admission remains open. [CSV](comparison.csv); raw: `results/p-entry-contract-refresh-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes; changed ELF',changed,'target diagnostics',movements,'ID differences',different)
