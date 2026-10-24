from pathlib import Path
import csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-sentinel-early-exits-20261023';out=r/'experiments/p-asm-files/sentinel-early-exits-20261023'
cols=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
 rows.append(dict(zip(cols,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
m=json.load(open(raw/'selected/measurement-summary.json'));broad=json.load(open(raw/'measurement-summary.json'))
assert m['body_gains']==m['whole_image_gains']==['regs_query_register_name'] and not m['body_losses'] and not m['whole_image_losses']
assert broad['body_losses']==broad['whole_image_losses']==['init_scattered_cpuid_features'] and not broad['isolated_body_losses']
for item,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('installed_whole_image',item,m['metrics']['retained'][key],m['metrics']['after'][key],'Selective register-name unit update; no losses')
 add('withheld_broad_trial',item,broad['metrics']['before'][key],broad['metrics']['after'][key],'Both fresh arms lack prior init_scattered_cpuid_features evidence; seven other rebuilt units withheld')
add('installed_whole_image','compiled_original_units',15341,15341,'20965 original image functions')
for scope,measure in [('broad',broad),('selected',m)]:
 for arm in ['before','after']:
  for key,value in measure['metrics'][arm].items():
   if isinstance(value,int):add(scope+'_'+arm,key,'',value)
  for key,value in measure['metrics'][arm]['stops'].items():add(scope+'_first_stop_'+arm,key,'',value)
  folder=raw/('selected'if scope=='selected'else'');match=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(folder/'verify.log').read_text(),re.M);assert match
  add(scope+'_fresh_KVM_checks',arm,'',int(match[3]),match[2]+' exact full-ELF/field-authority reuses')
pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']};different=0
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
for name,b in sorted(pair['before'].items()):
 a=pair['after'][name];ident=str(a['id']);objects=[]
 for arm in ['before','after']:
  p=raw/arm/'load-objects'/(ident+'.o.gz');objects.append(gzip.decompress(p.read_bytes())if p.exists()else None)
 changed=objects[0]!=objects[1];different+=changed
 add('broad_paired_root',name,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(dict(id=a['id'],ELF_changed=changed,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),installed=name=='regs_query_register_name'),separators=(',',':')))
add('broad_cohort','changed_ELFs','',different)
for x in csv.DictReader(open(raw/'chained-census.csv')):add('source_closed_Cpp_census',x['function'],'',int(x['chained_fields']),'sentinel tests='+x['sentinels'])
old={x['function']for x in csv.DictReader(open(raw/'census-before.csv'))};new={x['function']for x in csv.DictReader(open(raw/'census-after.csv'))};assert new-old=={'regs_query_register_name','hid_ignore'}
for name in sorted(new-old):add('new_sentinel_candidate',name,0,1,'hid_ignore remains at verifier complexity in the broad trial')
add('compiler_rule','mandatory_sentinel','','early exit or latch','Actual next-row zero initializer; unit stride; cursor starts at complete allocation; sentinel test dominates every backedge; exact scalar row recurrence; one rewrite per cursor')
add('compiler_rule','chained_immutable_fields','','exact initializer projection','LLVM GEP offsets; power-of-two rows; exact scalar/pointer leaf types; real addresses and modular index arithmetic retained; no padding, partial reads, mutable state, trust or new source guards')
controls=json.load(open(raw/'controls-delivered/summary.json'));assert controls['host_pairs']==24576 and controls['negative_groups']==14
for key,value in controls.items():add('source_controls',key,'',value,'Host diagnostics; no Linux-function execution claim')
for label in ['existing-chained','field-controls','storage-controls','table-controls']:add('additional_controls',label,'','passed',(raw/(label+'.log')).read_text().strip())
execution=json.load(open(raw/'graph-sentinel-exits-summary.json'));assert len(execution)==1
x=execution[0];assert x['cases']==4096 and x['rc']==0 and x['return_and_all_bytes_equal']
add('native_eBPF_KVM_comparison','regs_query_register_name','',4096,'Actual Linux function unchanged; all 21 possible table-pointer identities and NULL observed through a generated ordinal caller; every valid register offset, adjacent invalid offsets, UINT32_MAX and random 32-bit inputs; no cross-machine raw-address comparison; bounded checks not a proof')
add('execution_fixture','externally_modified_IO','','volatile loads and result store','Earlier scalar-only internal I/O folded to constant zero and lost its result map; corrected test caller only. Original function unchanged by llvm-diff against unobserved source')
for folder in ['before-field-combination','instcombine-trial','zero-object-fixture-trial']:
 verdict=json.load(open(raw/folder/'graph-sentinel-exits-summary.json'))[0]
 add('retained_failed_execution',folder,'',verdict['rc'],json.dumps(verdict,separators=(',',':')))
add('withheld_prototype','InstCombine','','not delivered','Standard address combining did not expose these exact chained fields; its two changed-statistic/shape assertions are retained with corrected diagnostic tests. Final implementation uses the explicit address matcher; original existing tests pass unchanged')
add('withheld_evidence','init_scattered_cpuid_features',1,0,'Both broad fresh arms lose the older independent verdict; selective update leaves this unit and its evidence intact')
assert not json.load(open(raw/'source-drift.json'))
add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM 18.1.3; BPF v3; frozen tested dependencies match delivered source')
add('kernel','admission','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no budgets changed; upstream-stock admission remains open')
add('kernel','execution','','Linux 7.1.8 #6','Actual KVM; unbound source recompiled against actual execution BTF; native #10 runs separately; no numeric binding edits')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +1 admitted body/+1 complete closure, reaching 3,424 bodies/3,253 complete closures (15,341/20,965 compiled), with no losses.** The compiler now recognizes mandatory next-row sentinels before early exits and projects exact immutable fields through chained LLVM addresses. The C++ census selects eight functions; 44 paired relinks and ten fresh KVM admission checks gain `regs_query_register_name`. Only its unit is retained because both broad arms lose older evidence elsewhere. All 4,096 native/eBPF KVM comparisons pass, observing every possible returned pointer identity and NULL; 24,576 host comparisons and fourteen rejection groups also pass. Admission uses #10’s existing extensions/limit, execution #6. [CSV](comparison.csv); raw: `results/p-sentinel-early-exits-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes; changed_ELFs',different)
