#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract the scalar call-result compiler replay and its rejected wider trial."""
from pathlib import Path
import csv
import gzip
import json

ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-narrow-call-results-20261022'
OUT=Path(__file__).resolve().parent

def read(path):
    return json.loads((RAW/path).read_text())

def stop(row):
    return row.get('load_verifier_class')or row.get('verifier_class')or row.get('verification','unmeasured')

def main():
    final=read('final/measurement-summary.json');wide=read('measurement-summary.json')
    assert not final['gains']and not final['losses']
    assert final['metrics']['before']['closure_complete']==final['metrics']['after']['closure_complete']==3235
    assert final['metrics']['before']['named']==final['metrics']['after']['named']==3376
    assert final['metrics']['retained']==dict(closure_complete=3235,named=3386)
    assert len(read('final/identical-relinks.json'))==259
    before={x['function']:x for x in read('before/verdicts.json')}
    after={x['function']:x for x in read('final/after/verdicts.json')}
    trial={x['function']:x for x in read('after/verdicts.json')}
    assert len(before)==len(after)==len(trial)==286
    rows=[]
    def add(kind,name,before='',after='',detail='',evidence=''):
        rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    prefix='results/p-narrow-call-results-20261022/'
    for name,b,a in [('complete_closures',3235,3235),('admitted_original_bodies_fresh',3376,3376),('compiled_originals',15341,15341),('image_originals',20965,20965)]:
        add('whole_image',name,b,a,'Final C ABI width projection; fresh paired baseline.',prefix+'final/measurement-summary.json')
    add('baseline','retained_original_body_receipts',3386,3376,'Ten stale admissions fail on fresh replay in both final arms; zero complete closures lost.',prefix+'final/before-image-state.json')
    old=json.loads((ROOT/'results/p-address-scalar-context-20261022/after-image-state.json').read_text())
    current=read('final/after-image-state.json');withdrawn=sorted({x['function']for x in old if x['admitted']}-{x['function']for x in current if x['admitted']})
    assert len(withdrawn)==10
    for name in withdrawn:add('baseline_withdrawal',name,'retained admission',stop(after[name])if name in after else'unconfirmed body','Fresh failure or missing confirmed body evidence occurs equally before and after the compiler fix.',prefix+'final/measurement-summary.json')
    census=[line.split('\t')for line in(RAW/'census.tsv').read_text().splitlines()]
    assert len(census)==3 and len({x[1]for x in census})==2
    add('census','original_units_read',15341,15341,'C++ LLVM reader; three narrow ABI result calls in two units.',prefix+'census.tsv;results/p-source-scalar-context-20261022/units-0.tsv')
    for ident,root,caller,callee,width in census:
        add('narrow_call',root,0,width,json.dumps(dict(id=int(ident),caller=caller,callee=callee)),prefix+'census.tsv')
    add('compiler','source_value_rule','C i1/i8/i16','same source value','Materialize logical return-register bits at address or memory-extent consumers. Keep source call, global callee check, function type and ABI attributes. No guessed array bound.',prefix+'final/identical-relinks.json')
    add('relink','final_roots',286,286,'259 exact ELF and field-contract identities; 26 component-link refusals and one codegen refusal in each arm. Source units remain unchanged.',prefix+'final/after/verdicts.json')
    for name in sorted(before):
        b,a,t=before[name],after[name],trial[name]
        detail=dict(id=a['id'],before_rc=b.get('rc'),after_rc=a.get('rc'),wide_trial_rc=t.get('rc'),message=a.get('load_verifier_message')or a.get('verifier_message'),trial_message=t.get('load_verifier_message')or t.get('verifier_message'),wide_trial_stop=stop(t))
        if a['verification']=='link_failure':
            p=RAW/'before/link'/str(a['id'])/'compiled-dependencies.gz'
            if p.exists():
                lines=gzip.decompress(p.read_bytes()).decode(errors='replace').splitlines();errors=[s for s in lines if s.startswith('component unit ')];detail['terminal_link_error']=errors[-1]if errors else lines[-1]
        add('root',name,stop(b),stop(a),json.dumps(detail),prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    for name in ['test_native_scalar_results','test_compiled_scalar_results']:
        with(RAW/(name+'-installed.csv')).open()as f:controls=list(csv.DictReader(f))
        assert len(controls)==(20 if name.startswith('test_native')else 35)
        assert all(x['idempotent']=='1'for x in controls)
        for x in controls:add('compiler_control',name+':'+x['case'],'',x['normalized'],'Host diagnostic; source ABI and direct call retained; width, linkage, attributes, consumer and target controls.',prefix+name+'-installed.csv')
    control=read('control-summary.json');assert control['cases']==267 and control['equal']
    assert read('control-canonical/verdicts.json')==read('control-l1/verdicts.json')==dict(before=5,after=0)
    add('KVM_differential','narrow_C_result',0,267,'Synthetic C compiler control; baseline fails unbounded table index, final object loads on both images and matches separate native execution on all inputs. Not an original-kernel-function execution claim.',prefix+'control-summary.json;'+prefix+'control-native;'+prefix+'control-canonical;'+prefix+'control-l1')
    assert read('wide/control-summary.json')==dict(cases=267,equal=True)
    add('KVM_differential','wider_source_body_control',0,267,'Isolated trial: all-return known-bit proof; same separate native/BPF inputs. Trial is not installed.',prefix+'wide/control-summary.json')
    assert not wide['gains']and len(wide['losses'])==18
    assert wide['metrics']['after']['closure_complete']==3217
    for arm in ['before','after']:
        m=wide['metrics'][arm]
        add('wider_trial',arm,'',m['closure_complete'],json.dumps(m),prefix+'measurement-summary.json')
    add('wider_trial','withdrawn_complete_closure_evidence',3235,3217,'Eighteen closures lose confirmation when stale checks for changed bodies are withdrawn; paired load outcomes and first stops are unchanged. This is evidence loss, not eighteen new verifier rejections.',prefix+'measurement-summary.json;'+prefix+'retired-unmatched-checks.json')
    for name in wide['losses']:add('wider_trial_withdrawal',name,'confirmed','needs fresh body evidence','Rejected wider transformation; final installed compiler retains its earlier proof.',prefix+'measurement-summary.json')
    changed=read('changed-bodies.json')
    add('wider_trial','changed_global_function_symbols',0,len(changed['functions']),'Call destination immediates ignored when comparing function bytes. Retire unmatched changed-body receipts conservatively. Wider pass remains isolated without image benefit.',prefix+'changed-bodies.json;'+prefix+'retired-unmatched-checks.json')
    add('wider_census','source_proven_small_results','',124,'854 potential call edges; LLVM KnownBits across every return of exact definitions. The post-link trial also sees provider bodies. No source-call range assumption is invented.',prefix+'range-potential.tsv')
    add('census','ordinary_pure_integer_helpers',0,0,'Read-only diagnostic: relaxed source-function scan adds no matches beyond the retained generated helpers.', 'results/p-source-scalar-context-20261022/new-matches.tsv;results/p-source-scalar-context-20261022/census.tsv')
    for arm in ['before','after']:
        count=len(list((RAW/arm/'partial').glob('*.json')))
        add('fresh_KVM_admission_records',arm,'',count,'Completed fresh original-image load records, excluding exact-ELF/field-contract reuses.',prefix+arm+'/partial')
    messages=[x.get('load_verifier_message')or x.get('verifier_message')or''for x in current if not x['admitted']]
    for name,count in dict(nullable_pointer=sum('mem_or_null'in m or'trusted_ptr_or_null_'in m for m in messages),typed_pointer=sum('expected=ptr_'in m for m in messages),scalar_dereference=sum("invalid mem access 'scalar'"in m for m in messages),map_value_to_typed_pointer=sum(m=='R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'for m in messages)).items():
        add('remaining_stops',name,'',count,'Observed first stops; pointer capabilities are not supplied by scalar result width.',prefix+'final/after-image-state.json')
    add('verifier_scope','canonical_coverage','','Linux 7.1.8 #10','Legacy MAX_SUBPROGS=2048 versus upstream 256 and missing newer global-argument tags. Upstream-stock admission remains open. No kernel or budget change.',prefix+'before/kvm')
    add('verifier_scope','execution_image','','entry-site-image-20261019','Separate KVM execution image; canonical coverage is load-only. Native oracle runs in a separate canonical guest.',prefix+'control-l1/command.json;'+prefix+'control-native/command.json')
    add('publication','commit_and_push','','blocked','Existing .git/index.lock; wait/retry only, no lock removed or bypassed.',prefix+'publication-final.log')
    with(OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<=1_000_000
    (OUT/'analysis.md').write_text('C ABI lowering now materializes narrow scalar result bits at global BPF calls; **55 compiler controls** and **267 separate native/eBPF KVM comparisons** pass. The 15,341-unit census finds three calls in two roots refused earlier by state binding. **286 paired relinks** reproduce 259 identical objects: complete closures remain **3,235/20,965 (+0)**. Fresh replay withdraws ten stale body receipts equally in both arms (**3,386 → 3,376**). The wider trial withdraws evidence for 18 closures without gaining a load and stays isolated. Raw: `results/p-narrow-call-results-20261022/` and `results/p-source-scalar-context-20261022/`. Upstream-stock admission remains open. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=0,compiler_controls=55,differential_cases=267)))

if __name__=='__main__':main()
