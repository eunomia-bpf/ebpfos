from pathlib import Path
import collections,csv,gzip,json
r=Path('/workspaces/repository');raw=r/'results/p-packet-reader-joins-20261023';out=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-summary.json'));rows=[];columns=['kind','item','before','after','delta','detail']
def add(kind,item,before='',after='',detail=''):
 rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
assert all(not m[key]for key in ['body_gains','body_losses','whole_image_gains','whole_image_losses'])
for item,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image',item,m['metrics']['retained'][key],m['metrics']['after'][key],'Candidate withheld; unchanged installed bank')
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; focused replay, no new full census')
pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']}
for arm in pair:
 for key,value in m['metrics'][arm].items():
  if isinstance(value,int):add('paired_'+arm,key,'',value)
 for key,value in m['metrics'][arm]['stops'].items():add('first_stop_'+arm,key,'',value)
changed=[]
def message(x):return x.get('load_verifier_message')or x.get('verifier_message')or x.get('compiler_message')or x['verification']
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];same=message(b)==message(a)and b.get('rc')==a.get('rc')
 if not same:changed.append(n)
 add('paired_root',n,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(dict(id=a['id'],before_stop=message(b),after_stop=message(a),before_body=b.get('own_body_verdict'),after_body=a.get('own_body_verdict')),separators=(',',':')))
assert changed==['acpi_ut_get_expected_return_types'],changed
add('class_progress','link_refusals',17,16,'Missing saved transport on ordinary strlen declaration now uses its matching source prototype; ACPI output then rejects R6 mem_or_null')
checks=json.load(open(raw/'source-declaration-controls/summary.json'));assert checks['controls']==20 and checks['host_return_and_memory_pairs']==24576
add('host_controls','source_declaration_contract_cases','',checks['controls'],'Source widths, conventions, missing debug, promoted inputs and packed declarations; native declarations retain native imports')
add('host_controls','return_and_all_memory_comparisons','',checks['host_return_and_memory_pairs'],'Six layouts x4096 inputs; bounded host controls, no Linux execution comparison')
add('KVM_admission','fresh_checks',0,1,'200 exact ELF/field-authority reuses across 234 relinks; final new ACPI load rejected; no fresh differential execution')
add('diagnostic_failures','initial_build','','missing ownership header','Frozen relative dependency copied; subsequent linker build passed')
add('diagnostic_failures','initial_preparation','','candidate linker not built yet','Retained completed baseline; retry after build supplies all117 rows')
add('diagnostic_failures','test_native_declaration','','incorrect rejection expectation','Native import preservation is correct; final controls explicitly check it')
add('diagnostic_failures','historical_layout_suite','','baseline already supports promoted slots','Suite baseline expectation fails after60 earlier cases; not counted as a passing regression suite')
state=json.load(open(r/'results/p-result-entry-refresh-20261023/retained-image-state.json'));closed=set(json.load(open(r/'results/p-source-address-arithmetic-20261022/actual-source-closed.json')));orig=set(json.load(open(r/'results/p-pointer-results-20261020/original-names.json')))
remaining=[x for x in state if x['function']in closed&orig and not x.get('admitted')]
for key,value in collections.Counter(x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification','unmeasured')for x in remaining).most_common():add('remaining_source_closed_first_class',key,'',value)
add('prior_diagnostic','largest_typed_entry_class','','153 roots; gain0','Already replayed in entry-source-refresh-20261023; not repeated')
add('prior_diagnostic','constant_recursion_missing_helper','','17 roots; gain0','Already repaired in finite-recursion-reach-20261022; next unknown pointer-size contract remains; not repeated')
add('compiler','identity','','LLVM18.1.3/BPFv3','Out-of-tree C++ source-declaration recovery; no installed product edit')
add('kernel','identity','','Linux 7.1.8 #10','Actual KVM; existing 2048-subprogram limit versus upstream256 and approved extensions unchanged; upstream-stock admission unmeasured')
publication=raw/'publication-summary.json'
if publication.exists():
 summary=json.load(open(publication));assert summary['verified_steps']==63 and summary['push_complete']
 add('published_prior_work','admitted_original_bodies',3238,3428,'Earlier verified compiler/coverage steps; publication gain, separate from the zero-gain candidate')
 add('published_prior_work','complete_original_closures',3058,3256,'Earlier verified compiler/coverage steps; focused bank updates, not a fresh full census')
 add('publication','separate_verified_commits','',summary['verified_steps'],'Each saved step committed and pushed separately; no guest rerun implied')
 add('publication','frozen_publisher_recoveries','',13,'Nineteen earlier compiler/test snapshots recovered by original hashes; committed bytes checked; later working files retained')
 add('publication','format_normalizations','',len(json.load(open(raw/'publication-format-normalization.json'))),'CSV values and Python syntax trees unchanged; initial Git whitespace refusal retained')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
text='**Whole-image gain from earlier verified work: +190 admitted bodies/+198 complete closures, reaching 3,428/3,256 (15,341/20,965 compiled).** All 63 saved steps are committed and pushed separately. Today’s generic source-declaration trial removes one linker refusal across 117 paired relinks, then fails nullable-memory checking: new gain 0, no losses, candidate withheld. Twenty contract controls and 24,576 host comparisons pass; one fresh KVM admission rejects, with 200 exact checks reused. No new differential execution; admission uses Linux 7.1.8 #10’s existing extensions/limit. [CSV](comparison.csv); raw: `results/p-packet-reader-joins-20261023/`.\n'
if publication.exists():(out/'analysis.md').write_text(text)

print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes')
