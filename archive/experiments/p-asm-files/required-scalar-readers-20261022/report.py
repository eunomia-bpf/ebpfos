#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract paired image admission and separate native/eBPF execution evidence."""
from pathlib import Path
import csv,json,collections
ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-required-scalar-readers-20261022'
OUT=Path(__file__).resolve().parent

def read(path):return json.loads((RAW/path).read_text())
def stop(row):return row.get('load_verifier_class') or row.get('verifier_class') or row.get('verification','unmeasured')
def message(row):return row.get('load_verifier_message') or row.get('verifier_message') or ''

def main():
    summary=read('measurement-summary.json');b=summary['metrics']['before'];a=summary['metrics']['after'];rows=[]
    before={x['function']:x for x in read('before/verdicts.json')};after={x['function']:x for x in read('after/verdicts.json')}
    assert len(before)==len(after)==259
    prefix='results/p-required-scalar-readers-20261022/'
    def add(kind,name,before='',after='',detail='',evidence=''):
        rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    for name,x,y in [('complete_closures',b['closure_complete'],a['closure_complete']),('admitted_original_bodies',b['named'],a['named']),('compiled_originals',15341,15341),('image_originals',20965,20965)]:
        add('whole_image',name,x,y,'Same original graph and retained unit bank; only the C++ linker reader refinement differs.',prefix+'measurement-summary.json')
    for metric in ['closure_complete','named']:
        add('baseline_refresh',metric,summary['metrics']['retained'][metric],b[metric],'Fresh paired baseline; do not attribute baseline artifact/evidence changes to the compiler fix.',prefix+'measurement-summary.json')
    for name in sorted(before):
        x,y=before[name],after[name]
        detail=dict(id=y['id'],before_rc=x.get('rc'),after_rc=y.get('rc'),before_message=message(x),after_message=message(y),closure_gain=name in summary['gains'],closure_loss=name in summary['losses'])
        add('paired_root',name,stop(x),stop(y),json.dumps(detail,sort_keys=True),prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    for name in summary['gains']:add('closure_gain',name,False,True,'Original image closure; all required compiled bodies have retained verifier evidence.',prefix+'after-image-state.json')
    for name in summary['losses']:add('closure_loss',name,True,False,'Retained honestly; inspect paired root and retired body evidence.',prefix+'after-image-state.json')
    census=list(csv.reader((RAW/'census-all.tsv').open(),delimiter='\t'));assert len(census)==242
    add('census','compiled_units_scanned',15341,15341,'C++ LLVM reader scans the complete retained compiled bank; nine affected roots among the initial 605 entry/pointer/prototype refusals.',prefix+'units-all.tsv;'+prefix+'census-all.tsv')
    for ident,name,count in sorted(census,key=lambda x:int(x[0])):
        add('reader_contract',name,'inferred typed role','required memory',json.dumps(dict(id=int(ident),arguments=int(count))),prefix+'census-all.tsv')
    controls=list(csv.reader((RAW/'controls.csv').open()));assert len(controls)==26
    assert (RAW/'controls.csv').read_bytes()==(RAW/'installed-controls.csv').read_bytes()
    for name,changed,verdict in controls:
        assert verdict=='pass';add('compiler_control',name,'',int(changed),'Instructions and source types unchanged; no LLVM nonnull added; failed probes unchanged; second invocation unchanged.',prefix+'controls.csv;'+prefix+'installed-controls.csv')
    graph=read('graph-summary.json');total=0
    for item in graph:
        assert item['rc']==0
        if item['mode']=='l1':assert item['return_and_all_bytes_equal'];total+=item['cases']
        add('KVM_differential',item['function'],item['mode'],item['cases'],json.dumps(item),prefix+'graph-'+item['mode']+'/'+item['function']+'-after.execution;'+prefix+'graph-native/'+item['function']+'-native.execution')
    assert total==3072,total
    add('execution_scope','original_kernel_readers','',total,'Native canonical IR bodies run unchanged in a separate Linux guest. Tests cover destination-ID decoding and subbuffer-size arithmetic, including u32 wrapping, and compare all object bytes. These two existing readers are regression controls, not newly completed closures or an all-states proof.',prefix+'execution;'+prefix+'graph-summary.json')
    for arm in ['before','after']:
        states=read(arm+'-image-state.json');messages=[message(x)for x in states if not x['admitted']]
        counts=collections.Counter(message(x)for x in states if not x['admitted'] and message(x))
        for text,count in counts.most_common(10):add('remaining_first_stop',text,arm,count,'Whole-image retained first diagnostic; newly exposed failures are not admissions.',prefix+arm+'-image-state.json')
    for old,new,count in sorted((x,y,n)for (x,y),n in collections.Counter((stop(before[k]),stop(after[k]))for k in before if stop(before[k])!=stop(after[k])).items()):
        add('stop_transition',old,old,new,str(count)+' paired roots',prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    initial={x['function']:x for x in read('initial-after/verdicts.json')}
    for name in sorted(before):
        x,y=before[name],initial[name]
        if x.get('rc')==0 and y.get('rc')!=0:
            assert after[name].get('rc')==0,(name,after[name])
            add('rejected_intermediate',name,message(y),'restored admission','Unscoped recovery strengthened a private provider interface. The final rule applies only to selected entries; private source transports remain intact.',prefix+'initial-after/verdicts.json;'+prefix+'after/verdicts.json')
    add('compiler_identity','LLVM','','18.1.3','Frozen preceding compiler sources plus this reader header and the linker entry selection; ordinary eBPF v3 codegen.',prefix+'build-frozen-linker.log')
    add('verifier_scope','canonical_coverage','','Linux 7.1.8 #10','Legacy MAX_SUBPROGS=2048 versus upstream 256; missing newer global argument tags. Load-only canonical checks; upstream-stock admission remains open. No image, verifier or budget changes.',prefix+'graph-canonical/command.json')
    add('verifier_scope','separate_execution_image','','entry-site-image-20261019','Separate image supports SYSCALL TEST_RUN; native and eBPF run in distinct guests on identical inputs.',prefix+'graph-l1/command.json')
    add('publication','commit_and_push','','blocked','Existing .git/index.lock; wait/retry only, no lock removed or bypassed.',prefix+'publication-final.log')
    with (OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert (OUT/'comparison.csv').stat().st_size<=1_000_000
    gain=a['closure_complete']-b['closure_complete'];body_gain=a['named']-b['named']
    (OUT/'analysis.md').write_text(f'Selected scalar-only entries now recover ordinary memory contracts from inferred typed roles; private callers retain their existing ABI. **26 compiler controls** and **3,072 separate native/eBPF KVM comparisons** pass. The 15,341-unit census finds 242 reader entries; 259 paired relinks change complete closures **{b["closure_complete"]:,} → {a["closure_complete"]:,}/20,965 ({gain:+})** and admitted bodies **{b["named"]:,} → {a["named"]:,} ({body_gain:+})**; remaining and newly exposed stops are in the CSV. Raw: `results/p-required-scalar-readers-20261022/`. Canonical coverage uses Linux 7.1.8 #10; upstream-stock admission remains open. Publication is blocked by the existing Git index lock. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=gain,body_gain=body_gain,controls=26,KVM_pairs=total)))

if __name__=='__main__':main()
