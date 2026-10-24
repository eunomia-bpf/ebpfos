from pathlib import Path
import csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-nullable-entry-refresh-20261023';out=r/'experiments/p-asm-files/nullable-entry-refresh-20261023';out.mkdir(parents=True,exist_ok=True)
m=json.load(open(raw/'selected/measurement-summary.json'));broad=json.load(open(raw/'measurement-summary.json'));cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
assert m['body_gains']==['acpi_ev_get_gpe_device'] and m['whole_image_gains']==['acpi_ev_get_gpe_device'] and not m['body_losses'] and not m['whole_image_losses']
assert broad['body_losses']==['special_hex_number'] and not broad['isolated_body_losses']
for title,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('installed_whole_image',title,m['metrics']['retained'][key],m['metrics']['after'][key],'Only the selected ACPI unit is installed')
 add('withheld_broad_trial',title,broad['metrics']['before'][key],broad['metrics']['after'][key],'197-unit bank withheld; both fresh arms lack prior special_hex_number body evidence')
add('installed_whole_image','compiled_original_units',15341,15341,'20965 original image functions; existing generic compiler; no new lowering rule')
for scope,measure in [('broad',broad),('selected',m)]:
 for arm in ['before','after']:
  for key,value in measure['metrics'][arm].items():
   if isinstance(value,int):add(scope+'_'+arm,key,'',value)
  for key,value in measure['metrics'][arm]['stops'].items():add(scope+'_first_stop_'+arm,key,'',value)
  p=raw/('selected'if scope=='selected'else'')/'verify.log';q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',p.read_text(),re.M);assert q
  add(scope+'_fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses')
initial={x['function']:x for x in json.load(open(raw/'initial-rows.json'))};pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};changed=0;left=[]
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];ident=str(a['id']);data=[]
 for arm in ['before','after']:
  p=raw/arm/'load-objects'/(ident+'.o.gz');data.append(gzip.decompress(p.read_bytes())if p.exists()else None)
 different=data[0]!=data[1];changed+=different
 detail=dict(id=a['id'],ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_body=b.get('own_body_verdict'),after_body=a.get('own_body_verdict'),installed=n=='acpi_ev_get_gpe_device')
 add('broad_paired_root',n,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(detail,separators=(',',':')))
 if n in initial and (a.get('load_verifier_class')or a.get('verifier_class'))!='pointer_provenance':
  left.append(n);add('trial_left_nullable_stop',n,stop(initial[n]),stop(a),'Installed only for acpi_ev_get_gpe_device')
add('broad_cohort','changed_ELFs','',changed);add('broad_cohort','targets_leaving_nullable_stop','',len(left))
add('withheld_evidence','special_hex_number',1,0,'Both broad fresh arms lose this prior independent body verdict; this is not an isolated source-rebuild regression. Selected ACPI update leaves its input units and prior evidence intact')
add('selected_bank','updated_units','',1,'Fresh selective relinks reuse exact newly measured ELF and field-authority bytes in both arms; all other 196 candidate units remain outside installed bank')
add('source_ABI','ACPI traversal context','','24-byte writable source record','Existing generic source-record lowering replaces the inferred optional trusted-object contract; original operations, returns and pointer-value observations remain')
checks=json.load(open(raw/'graph-nullable-entry-summary.json'));assert len(checks)==1
for x in checks:
 assert x['cases']==4096 and x['rc']==0 and x['object_bytes']==192 and x['return_and_all_bytes_equal']
 add('native_eBPF_KVM_comparison',x['function'],'',x['cases'],json.dumps(x,separators=(',',':')))
add('execution_inputs','coverage','','4096 inputs','GPE counts 0,1,15,65535; 32-bit base/index boundary and wrap cases; node types including device 6 and other byte values; initialized status and pointer output; returns and all 192 observed bytes match; private pointers normalized; original function unchanged by llvm-diff; bounded checks not a proof')
assert not json.load(open(raw/'source-drift.json'))
add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM 18.1.3; BPF v3; frozen installed compiler matches delivered source; all 197 units rebuilt')
add('kernel','admission','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no budget change; upstream-stock admission remains open')
add('kernel','execution','','Linux 7.1.8 #6','Actual KVM; unbound source recompiled against actual execution-image BTF; native #10 runs separately; no numeric binding edits')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +1 admitted body/+1 complete closure, reaching 3,421 bodies/3,250 complete closures (15,341/20,965 compiled), with no losses.** Existing generic source-record lowering gives the ACPI traversal context its 24-byte writable-memory contract. Rebuilding 197 nullable-stop owners requires 292 paired link attempts and 226 fresh KVM admission checks; the broad bank loses one prior body verdict in both fresh arms, so only the ACPI unit is retained after isolated relinks preserve all earlier evidence. `acpi_ev_get_gpe_device` matches native Linux on 4,096 KVM inputs, including pointer outputs and all 192 object bytes. No new product rule; admission uses #10’s existing extensions/limit, execution #6. [CSV](comparison.csv); raw: `results/p-nullable-entry-refresh-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes; changed_ELFs',changed,'trial_nullable_exits',len(left))
