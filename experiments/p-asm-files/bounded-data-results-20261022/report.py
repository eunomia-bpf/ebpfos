#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract source-bounded result compilation, admission and oracle checks."""
from pathlib import Path
import csv,gzip,json,re
ROOT=Path(__file__).resolve().parents[3];RAW=ROOT/'results/p-bounded-data-results-20261022';OUT=Path(__file__).resolve().parent

def read(path):return json.loads((RAW/path).read_text())
def stop(x):return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification','unmeasured')

def main():
    summary=read('measurement-summary.json');b=summary['metrics']['before'];a=summary['metrics']['after'];assert (b['closure_complete'],a['closure_complete'],b['named'],a['named'])==(3244,3247,3384,3387)
    assert len(summary['gains'])==3 and not summary['losses'];rows=[];prefix='results/p-bounded-data-results-20261022/'
    def add(kind,name,before='',after='',detail='',evidence=''):rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    for name,x,y in [('complete_closures',3244,3247),('admitted_original_bodies',3384,3387),('compiled_originals',15341,15341),('image_originals',20965,20965)]:add('whole_image',name,x,y,'Five exact retained units recompiled; changed bodies and direct-caller receipts retired conservatively.',prefix+'measurement-summary.json')
    before={x['function']:x for x in read('before/verdicts.json')};after={x['function']:x for x in read('after/verdicts.json')};assert len(before)==len(after)==5
    for name in sorted(before):
        x,y=before[name],after[name];detail=dict(id=y['id'],closure_gain=name in summary['gains'],before_rc=x.get('rc'),after_rc=y.get('rc'),before_message=x.get('load_verifier_message')or x.get('verifier_message'),after_message=y.get('load_verifier_message')or y.get('verifier_message'))
        if y['verification']=='link_failure':
            lines=gzip.decompress((RAW/'after/link'/str(y['id'])/'compiled-dependencies.gz').read_bytes()).decode(errors='replace').splitlines();errors=[v for v in lines if v.startswith('component unit ')];detail['terminal_link_error']=errors[-1]if errors else lines[-1]
        add('root',name,stop(x),stop(y),json.dumps(detail),prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    census=list(csv.reader((RAW/'census-all.tsv').open(),delimiter='\t'));assert len(census)==5
    add('census','compiled_original_units',15341,15341,'C++ LLVM reader scans every compiled original unit; five finite result providers.',prefix+'census-all.tsv')
    for ident,root,fn,descriptor in census:add('finite_provider',fn,'pointer result',descriptor,json.dumps(dict(id=int(ident),unit=root)),prefix+'census-all.tsv')
    add('compiler','bounded_data_addresses','unsupported','finite selectors','Enumerate only original source-proven in-object addresses, including one-past; no scalar address reconstruction. Unknown ranges, overflowing generated offsets and multiple independent indices refuse.',prefix+'data-controls.csv')
    add('compiler','immutable_pointer_cells','runtime pointer loads','source initializer projection','Fold actual immutable LLVM cells through guarded GEPs, PHIs and selects. Mutable, volatile, atomic and unknown cells retain source IR. Projection applies only after the result transformation has succeeded.',prefix+'data-controls.csv;'+prefix+'exception-initializers.ll')
    add('compiler','equivalent_constant_addresses','separate selectors','one selector','Canonicalize only the same source data symbol and byte offset; preserve distinct objects and offsets.',prefix+'data-controls.csv')
    add('compiler_work_limit','finite_result_choices',128,256,'Compiler enumeration/decoder size only; every emitted body still uses unchanged verifier budgets and checks. 256-choice import passes; 257 distinct choices refuse.',prefix+'data-controls.csv')
    controls=list(csv.DictReader((RAW/'data-controls.csv').open()));assert len(controls)==36
    for x in controls:add('compiler_control',x['case'],'',x['lowered'],json.dumps(x),prefix+'data-controls.csv')
    host=json.loads((RAW/'host-projection.log').read_text().splitlines()[-1]);assert host['host_pairs']==8192 and host['mismatches']==0
    installed=[x for x in(RAW/'installed-data-controls.log').read_text().splitlines()if re.fullmatch(r'\d+,[01],1,1,1',x)]
    assert installed==[','.join(x.values())for x in controls]
    assert len(read('native-oracle-identities.json'))==3
    add('installed_validation','controls_and_observer',36,36,'Installed headers pass identical controls; installed observer reproduces verified native/BPF IR and layout. The separately executed native oracle binary is unchanged.',prefix+'installed-data-controls.log;'+prefix+'installed-fixture-control.log;'+prefix+'native-oracle-identities.json')
    add('host_differential','existing_finite_result_suite',0,8192,'Source effects, NULL, one-past, mutable writes, byval exclusions, idempotence and unit link-order controls; host diagnostic.',prefix+'host-projection.log')
    failed=read('initial-state-mismatches.json');assert failed['count']==101
    add('rejected_intermediate','immutable_joined_pointer_cells',101,0,'Initial scalar-return admission exposed 101 wrong NULL results for valid statuses. Joined immutable pointer loads still reached map data. Final C++ initializer projection repairs this; intermediate objects are retained as failures.',prefix+'initial-state-mismatches.json;'+prefix+'initial-after;'+prefix+'initial-graph-l1')
    for mode in ['canonical','l1']:
        old=read('initial-graph-'+mode+'/verdicts.json');assert old['acpi_ps_get_opcode_info-after']==6
        add('diagnostic','opcode_log_space_'+mode,'ENOSPC',0,'The unchanged 16 MB level-2 log filled after a safe-function trace. Retry uses level-1 diagnostics, without changing the eBPF object or verifier settings.',prefix+'initial-graph-'+mode+'/acpi_ps_get_opcode_info-after.verifier;'+prefix+'graph-'+mode+'/acpi_ps_get_opcode_info-after.verifier')
    graph=read('graph-summary.json');assert len(graph)==6;total=0
    for x in graph:
        assert x['rc']==0
        if x['mode']=='l1':assert x['return_and_all_bytes_equal'];total+=x['cases']
        add('KVM_differential',x['function'],x['mode'],x['cases'],json.dumps(x),prefix+'graph-'+x['mode']+'/'+x['function']+'-after.execution;'+prefix+'graph-native/'+x['function']+'-native.execution')
    assert total==131869,total
    for x in read('native-result-distributions.json'):add('KVM_observed_results',x['function'],'',len(x['outcomes']),json.dumps(x['outcomes']),prefix+'graph-native/'+x['function']+'-native.execution')
    add('oracle_scope','original_function_bodies','','unchanged','Canonical source IR functions run natively in a separate Linux guest; llvm-diff checks retained function bodies. Native projection identifies the original data address; BPF uses the exported selector via ordinary source argument packing. This tests the physical result ABI.',prefix+'execution;'+prefix+'native-extract-command.json')
    add('execution_scope','input_and_state_coverage','',total,'All 65536 opcode values; all 16-bit statuses plus 24 high-bit cases; 773 function IDs. Status tests also compare two stack-tracking counters. Native/BPF stack-pointer addresses themselves are not compared. Bounded execution evidence, not all kernel states.',prefix+'execution')
    current=read('after-image-state.json');messages=[x.get('load_verifier_message')or x.get('verifier_message')or''for x in current if not x['admitted']]
    for name,count in dict(nullable_pointer=sum('mem_or_null'in m or'trusted_ptr_or_null_'in m for m in messages),typed_pointer=sum('expected=ptr_'in m for m in messages),scalar_dereference=sum("invalid mem access 'scalar'"in m for m in messages),map_value_to_typed_pointer=sum(m=='R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'for m in messages),map_value_result=sum(m=='At subprogram exit the register R0 is not a scalar value (map_value)'for m in messages)).items():add('remaining_first_stops',name,'',count,'Largest typed-object/context requirements remain open; this batch fixes finite pointer result transport.',prefix+'after-image-state.json')
    add('compiler_identity','LLVM','','18.1.3','C++ LLVM passes and MC toolchain; original eBPF v3 code generation.',prefix+'build-projection.log')
    add('verifier_scope','canonical_coverage','','Linux 7.1.8 #10','Legacy MAX_SUBPROGS=2048 versus upstream 256; missing newer global-argument tags. Upstream-stock admission remains open. No verifier or image changes.',prefix+'graph-canonical/command.json')
    add('verifier_scope','execution_image','','entry-site-image-20261019','Canonical coverage is load-only; separate execution image supports SYSCALL TEST_RUN.',prefix+'graph-l1/command.json')
    add('publication','commit_and_push','','blocked','Existing Git index lock; wait/retry only, no lock removed or bypassed.',prefix+'publication-final.log')
    with(OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<=1_000_000
    (OUT/'analysis.md').write_text('Source-bounded data addresses and immutable pointer cells now use the existing scalar result ABI, including loads through PHI nodes. **36 compiler controls**, **8,192 host pairs**, and **131,869 separate native/eBPF KVM comparisons** pass. A 15,341-unit census finds five providers; five paired relinks raise complete closures **3,244 → 3,247/20,965 (+3)** and admitted bodies **3,384 → 3,387 (+3)**, with no losses. Differential testing caught and repaired 101 wrong NULL results before delivery. Two earlier linking/import stops remain. Raw: `results/p-bounded-data-results-20261022/`. Upstream-stock admission remains open; Git publication is blocked by the existing index lock. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=3,compiler_controls=36,KVM_pairs=total)))
if __name__=='__main__':main()
