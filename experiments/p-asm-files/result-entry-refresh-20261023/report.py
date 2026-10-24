from pathlib import Path
import csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-result-entry-refresh-20261023';out=r/'experiments/p-asm-files/result-entry-refresh-20261023';cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
m=json.load(open(raw/'selected/measurement-summary.json'));broad=json.load(open(raw/'measurement-summary.json'));gains=['ZSTD_DDict_dictContent','btf_base_btf','get_named_trigger_data'];assert m['body_gains']==m['whole_image_gains']==gains and not m['body_losses']and not m['whole_image_losses'];assert broad['body_gains']==gains and not broad['body_losses']and not broad['whole_image_losses']
for title,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:add('installed_whole_image',title,m['metrics']['retained'][key],m['metrics']['after'][key],'Only the three accessor units retained; 41 other trial units remain outside bank')
add('installed_whole_image','compiled_original_units',15341,15341,'20965 original image functions; current compiler; no new product rule')
for scope,measure in [('broad',broad),('selected',m)]:
 for arm in ['before','after']:
  for key,value in measure['metrics'][arm].items():
   if isinstance(value,int):add(scope+'_'+arm,key,'',value)
  for key,value in measure['metrics'][arm]['stops'].items():add(scope+'_first_stop_'+arm,key,'',value)
  folder=raw/('selected'if scope=='selected'else'');match=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(folder/'verify.log').read_text(),re.M);assert match
  add(scope+'_fresh_KVM_checks',arm,'',int(match[3]),match[2]+' exact full-ELF/field-authority reuses')
initial={x['function']:x for x in json.load(open(raw/'initial-rows.json'))};pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']};changed=0;left=[]
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
for name,b in sorted(pair['before'].items()):
 a=pair['after'][name];objects=[]
 for arm in ['before','after']:
  p=raw/arm/'load-objects'/(str(a['id'])+'.o.gz');objects.append(gzip.decompress(p.read_bytes())if p.exists()else None)
 different=objects[0]!=objects[1];changed+=different
 add('broad_paired_root',name,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(dict(id=a['id'],ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),installed=name in gains),separators=(',',':')))
 if name in initial and(a.get('load_verifier_class')or a.get('verifier_class'))!='return_abi':left.append(name);add('trial_left_pointer_return_stop',name,stop(initial[name]),stop(a),'Installed only for the three verified accessor gains')
add('broad_cohort','changed_ELFs','',changed);add('broad_cohort','targets_leaving_pointer_return_stop','',len(left))
checks=json.load(open(raw/'graph-result-entries-summary.json'));assert len(checks)==12
counts={n:0 for n in gains};sizes={}
for x in checks:
 name,variant=x['function'].rsplit('_',1);assert name in gains and x['cases']==1024 and x['rc']==0 and x['return_and_all_bytes_equal'];counts[name]+=x['cases'];sizes[name]=x['object_bytes'];add('native_eBPF_KVM_comparison',x['function'],'',x['cases'],json.dumps(x,separators=(',',':')))
assert all(n==4096 for n in counts.values());assert sizes==dict(ZSTD_DDict_dictContent=27416,btf_base_btf=312,get_named_trigger_data=184)
add('execution_inputs','coverage','','12288 inputs','Each original accessor: four fixtures x1024 inputs; source object and 64-byte pointee filled from random input words; field points at offsets 0/7/63 or NULL; returned pointer and all source/pointee bytes observed; actual private pointers normalized; no source global writes; unchanged original functions checked by llvm-diff; bounded tests not a proof')
add('reader_lowering','physical_input','','existing checked-reader path','Recompilation uses the checked-reader path rather than the older typed-object field access. No integer gains typed-pointer authority; no new source NULL/bounds guard or return-contract rule')
add('fixture_preparation','NULL pointer links','','corrected before execution','Three initial native fixture builders refuse scalar0 in pointer-link schema with exit9. NULL cases instead set the eight-byte field to zero. Raw failed logs retained; no execution credited to failed preparation')
assert not json.load(open(raw/'source-drift.json'));add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM18.1.3/BPFv3; frozen compiler matches current source')
add('kernel','admission','','Linux7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream256 and approved typed-store/global-contract extensions; no budgets changed; upstream-stock admission remains open')
add('kernel','execution','','Linux7.1.8 #6','Actual KVM; unbound source recompiled against actual execution BTF; native #10 runs separately; no numeric binding edits')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +3 admitted bodies/+3 complete closures, reaching 3,428 bodies/3,256 complete closures (15,341/20,965 compiled), with no losses.** Rebuilding 44 pointer-return owners with the existing reader lowering gives 89 paired relinks and 74 fresh KVM admission checks; seven owners reach different failures. Selective updates retain `ZSTD_DDict_dictContent`, `btf_base_btf` and `get_named_trigger_data`. Each matches native Linux on 4,096 KVM inputs, including NULL/pointee-offset results and all 27,416/312/184 observed bytes. No new product rule; admission uses #10’s existing extensions/limit, execution #6. [CSV](comparison.csv); raw: `results/p-result-entry-refresh-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes',changed,'changed ELFs',len(left),'return-stop exits')
