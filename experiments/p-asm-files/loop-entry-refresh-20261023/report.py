from pathlib import Path
import collections,csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-loop-entry-refresh-20261023';out=r/'experiments/p-asm-files/loop-entry-refresh-20261023';out.mkdir(parents=True,exist_ok=True)
m=json.load(open(raw/'measurement-summary.json'));cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
assert m['whole_image_gains']==['cpufreq_frequency_table_cpuinfo','exclusive_event_installable'] and not m['whole_image_losses'] and not m['body_losses']
assert m['body_gains']==['cpufreq_frequency_table_cpuinfo','exclusive_event_installable','ftrace_func_mapper_find_ip']
for title,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image',title,m['metrics']['retained'][key],m['metrics']['after'][key])
 add('current_relink_before_rebuild',title,m['metrics']['retained'][key],m['metrics']['before'][key])
 add('isolated_source_rebuild',title,m['metrics']['before'][key],m['metrics']['after'][key])
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; no new product rule')
for arm in ['before','after']:
 for key,value in m['metrics'][arm].items():
  if isinstance(value,int):add('cohort_'+arm,key,'',value)
 for key,value in m['metrics'][arm]['stops'].items():add('first_stop_'+arm,key,'',value)
 q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M);assert q
 add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses')
initial={x['function']:x for x in json.load(open(raw/'initial-rows.json'))};pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']}
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
changed=0;leaving=[]
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];ident=str(a['id']);data=[]
 for arm in ['before','after']:
  p=raw/arm/'load-objects'/(ident+'.o.gz');data.append(gzip.decompress(p.read_bytes())if p.exists()else None)
 different=data[0]!=data[1];changed+=different
 detail=dict(id=a['id'],ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_body=b.get('own_body_verdict'),after_body=a.get('own_body_verdict'),retained_stop=stop(initial[n])if n in initial else None)
 add('paired_root',n,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(detail,separators=(',',':')))
 if n in initial and (a.get('load_verifier_class')or a.get('verifier_class'))!='loop_bound':leaving.append(n);add('left_infinite_loop_stop',n,stop(initial[n]),stop(a))
add('cohort','changed_ELFs','',changed);add('cohort','roots_leaving_infinite_loop_stop','',len(leaving))
for n in m['body_gains']:add('new_original_body',n,0,1,'Current relink gain'if n!='ftrace_func_mapper_find_ip'else'Rebuilt own body admitted; ftrace_lookup_ip still rejects; no execution credit')
for n in m['whole_image_gains']:add('new_complete_original_closure',n,0,1,'Both current-linker arms admit; do not attribute this to a new C++ lowering rule')
execution=json.load(open(raw/'graph-loop-entry-summary.json'));assert sum(x['cases']for x in execution)==4096
for x in execution:
 add('native_eBPF_KVM_comparison',x['function'],'',x['cases'],json.dumps(x,separators=(',',':')))
 if x['cases']:assert x['object_bytes']==6096 and x['return_and_all_bytes_equal']
add('execution_inputs','exclusive_event_installable','','4096 separate native/eBPF KVM comparisons','Four well-formed circular lists with 0..3 events; same/different PMUs, exclusive capability and CPU matching/wildcards; return and all 6096 observed object bytes match; private pointer slots normalized; unchanged original function, bounded checks not a proof')
add('execution_refusal','cpufreq_frequency_table_cpuinfo','',0,'Native 4096 cases complete, eBPF load_rc=-13 before execution: pointer store into cpufreq_driver rejects a private map pointer as non-BTF; no same-input comparison claim or fabricated authority')
add('preparation_refusal','cpufreq_driver_type_lookup','',8,'Initial fixture builder cannot resolve named driver type; original recorded 208-byte object and boost offset 184 used on retry; function unchanged; initial setup has no execution credit')
census=r/'results/p-bounded-entry-access-20261023';formals=list(csv.DictReader(open(census/'census.csv')));assert len(formals)==429
assert all(x['existing_required']==x['variable_offset_required']for x in formals)
add('C++_nullable_access_census','source_functions','',197,'Whole source-complete nullable-stop cohort, including five cache-operation functions; prototype remains outside product code')
add('C++_nullable_access_census','new_entry_requirement_candidates','',0,'Variable GEP offsets bounded by ordinary KnownBits arithmetic add no candidate; original source NULL observations and mandatory-access proof retained; no new guards or LLVM nonnull facts')
for x in formals:add('C++_nullable_parameter',x['function']+':'+x['index'],int(x['existing_required']),int(x['variable_offset_required']),'source_bytes='+x['source_bytes'])
assert not json.load(open(raw/'source-drift.json'))
add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM 18.1.3; BPF v3; frozen installed compiler matches delivered source; all 104 owners rebuild')
add('kernel','admission','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no budget change; upstream-stock admission remains open')
add('kernel','execution','','Linux 7.1.8 #6','Actual KVM; unbound source recompiled against actual execution-image BTF; native #10 runs separately')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +3 admitted bodies/+2 complete closures, reaching 3,420 bodies/3,249 complete closures (15,341/20,965 compiled), with no losses.** Replaying 104 infinite-loop refusals through existing generic lowering requires 250 paired relinks and 48 fresh KVM admission checks: current relinking recovers two complete functions; rebuilding adds the ftrace mapper body, whose callee still refuses. `exclusive_event_installable` matches native Linux on 4,096 KVM inputs and all 6,096 object bytes. CPU-frequency execution refuses a private-pointer store into a kernel global; no comparison credit. A 429-parameter C++ nullable-access census finds no new candidate. No new product rule; admission uses #10’s existing extensions/limit, execution #6. [CSV](comparison.csv); raw: `results/p-loop-entry-refresh-20261023/`, `results/p-bounded-entry-access-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes; changed_ELFs',changed,'left_infinite_stop',len(leaving))
