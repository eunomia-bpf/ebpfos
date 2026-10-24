#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract complete-array compiler coverage and real KVM comparisons."""
from pathlib import Path
import collections,csv,gzip,json,re
ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-stack-aggregate-20261021'
OUT=Path(__file__).resolve().parent

def read(name):return json.loads((RAW/name).read_text())
def main():
    measurement=read('measurement-summary.json');m=measurement['metrics']
    assert m['retained']==dict(closure_complete=3231,named=3385)
    assert m['before']['closure_complete']==3231 and m['before']['named']==3385
    assert m['after']['closure_complete']==3233 and m['after']['named']==3386
    assert m['before']['program_loads']==0 and m['after']['program_loads']==2
    assert measurement['gains']==['bpf_stack_slot_alive','is_live_before'] and not measurement['losses']
    comparison=read('source-comparison.json');assert len(comparison)==3
    assert all(x['before_retained_identical']and x['before_object_retained_identical']and not x['paired_unit_identical']for x in comparison)
    normal=read('normal-link-check.json');assert len(normal)==2 and all(all(x[k]for k in ['original_retained_unit_bank','same_linked_object','normalized_in_normal_linker'])for x in normal)
    controls=read('controls-final/summary.json');assert controls['controls']==17 and controls['host_pairs']==2048
    assert all(controls[k]for k in ['native_unchanged','metadata_preserved','source_stores_preserved','idempotent'])
    existing=read('existing-finite-global/summary.json');assert existing['host_paired_cases']==352 and existing['differences']==0
    census=list(csv.reader((RAW/'census-after.tsv').open(),delimiter='\t'))
    assert read('census-completion.json')['rc']==0 and len(census)==12
    assert len({x[1]for x in census})==3
    assert len((RAW/'units.tsv').read_text().splitlines())==15341
    fixtures=read('fixture-names.json');graphs=read('graph-summary.json')
    assert len(fixtures)==9
    executed=[x for x in graphs if x['mode']=='l1'and x['arm']=='after']
    assert len(executed)==9 and sum(x['cases']for x in executed)==8256
    assert all(x['return_and_all_bytes_equal']and x['object_bytes']==304 for x in executed)
    assert all(x['rc']==(0 if x['arm']=='after'else 6)for x in graphs)
    receipt=read('receipt-audit.json')
    for arm in ['before','after']:
        assert receipt[arm]['roots']==4
        assert set(receipt[arm]['archive_members'])=={str(i)+ext for i in [9077,9078,9083,9091]for ext in ['.json','.verifier','.libbpf']}
    retained=read('retained-artifacts.json');assert len(retained)==126 and all((RAW/p).is_file()for p in retained)
    rows=[]
    def add(kind,name,before='',after='',detail='',evidence=''):
        rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    for name,before,after in [('original_image_functions',20965,20965),('compiled_originals',15341,15341),('complete_closures',3231,3233),('named_admitted_bodies',3385,3386),('complete_closure_losses',0,0),('fresh_successful_program_loads',0,2),('typed_pointer_call_stops',168,168),('scalar_dereference_stops',155,155),('stack_stops',4,3)]:
        add('metric',name,before,after,evidence='measurement-summary.json;before-image-state.json;after-image-state.json')
    add('metric','fresh_canonical_load_records',4,4,evidence='receipt-audit.json')
    add('metric','paired_relinks',4,4,evidence='before/preparation.json;after/preparation.json')
    add('metric','normal_pipeline_relinks','',2,'Original retained input units; exact accepted ELF equality.','normal-link-check.json')
    add('metric','compiled_unit_census','',15341,evidence='units.tsv;census-after.tsv;census-completion.json')
    add('metric','rewritten_compiled_units','',3,evidence='source-comparison.json')
    add('metric','native_KVM_comparison_pairs','',8256,evidence='graph-summary.json')
    add('metric','host_comparison_pairs','',2048,evidence='controls-final/summary.json')
    add('metric','existing_mutable_global_pairs','',352,evidence='existing-finite-global/summary.json')
    add('metric','source_recompilations','',0,'Three original compiled units are normalized and recompiled.','compile-summary.json;source-comparison.json')
    add('scope','compiler','LLVM 18.1.3','LLVM 18.1.3','BPF v3; no kernel, verifier, ABI permission or budget changes.','build-final.log')
    add('scope','verifier_image','','configured canonical coverage','Canonical Linux 7.1.8 #10 retains MAX_SUBPROGS=2048 versus upstream 256; this does not establish upstream-stock admission. Its fixtures are load-only; execution uses separate strict L1.','graph-canonical/command.json;graph-l1/command.json')
    for mode in ['native','canonical','l1']:
        text=(RAW/('graph-'+mode)/'serial.log').read_text(errors='replace');identity=re.findall(r'Linux \(none\)[^\r\n]+',text);assert identity
        add('image',mode,'',identity[0],evidence='graph-'+mode+'/serial.log')
    before={x['function']:x for x in read('before/verdicts.json')};after={x['function']:x for x in read('after/verdicts.json')}
    for name in measurement['gains']:
        a,b=before[name],after[name];assert a['rc']!=0 and b['rc']==0
        add('closure_gain',name,0,1,json.dumps(dict(before_message=a.get('verifier_message',''),after='complete original call closure',id=a['id'])),evidence='before/verdicts.json;after/verdicts.json')
    for name in ['fmt_spis_mask','record_stack_access']:
        add('remaining_source_target',name,'','',json.dumps({arm:{k:row.get(k)for k in ['verification','verifier_class','verifier_message','load_verifier_class','load_verifier_message','own_body_verdict','closure_blocker']}for arm,row in [('before',before[name]),('after',after[name])]}),evidence='before/verdicts.json;after/verdicts.json')
    for ident,root,fn,count,wrapped in census:
        add('census',root,'',int(wrapped),json.dumps(dict(id=int(ident),function=fn,array_cells=int(count),transparent_record=bool(int(wrapped)))),evidence='census-after.tsv')
    shapes=(RAW/'controls-final/shapes.ll').read_text();fixed=(RAW/'controls-final/after.ll').read_text()
    for name in re.findall(r'^define \S+ @(\w+)\(',shapes,re.M):
        body=fixed.split('@'+name+'(',1)[1].split('\n}',1)[0]
        add('control',name,'',int('array.read.value'in body),'Load metadata and source store count retained; only the selected cell is read.','controls-final/shapes.ll;controls-final/after.ll')
    native_diffs=0
    image={x['function']:x for x in read('before-image-state.json')}
    for label in fixtures:
        folder=RAW/'graphs'/label;count=len((folder/'requests').read_text().splitlines());assert count==(64 if label.endswith('null_frame')else 1024)
        diffs=list(folder.glob('native-unchanged-*.log'));assert diffs and all(not p.read_bytes()for p in diffs);native_diffs+=len(diffs)
        for arm in ['before','after']:
            for member in (folder/'members').read_text().splitlines()[1:]:
                assert gzip.decompress((folder/(arm+'-executed-'+member+'.bc.gz')).read_bytes())==gzip.decompress((RAW/arm/'units'/(str(image[member]['id'])+'.bc.gz')).read_bytes())
        for result in [x for x in graphs if x['function']==label]:
            add('differential',label+':'+result['mode']+':'+result['arm'],'',result['cases'],json.dumps(result),evidence='graph-'+result['mode']+'/'+label+'-'+result['arm']+'.execution')
    add('metric','unchanged_native_function_body_checks','',native_diffs,evidence='graphs/*/native-unchanged-*.log')
    add('excluded_fixture','bpf_stack_slot_alive','','not executed',json.dumps(read('excluded-caller-fixture.json')),'graphs/bpf_stack_slot_alive_current/before-link.log')
    add('excluded_diagnostic','early normal link','','fixed','Initial rule only ran during source ABI lowering; final link finalization handles retained units and produces byte-identical admitted ELF.','early-normal-link;normal-link-check.json')
    add('publication_checkpoint','commit and push','','blocked by existing .git/index.lock','AGENTS.md requires waiting and retrying; no lock removed.','publication-final.log')
    add('excluded_diagnostic','redundant predecessor census','','incomplete','Stopped redundant predecessor scan; only the completed after scan supplies the full 15,341-unit census.','census-before-incomplete.json;census-completion.json')
    with (OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert (OUT/'comparison.csv').stat().st_size<=1_000_000
    (OUT/'analysis.md').write_text('Lowering complete private arrays through padding-free record wrappers raises complete closures **3,231 → 3,233 (+2)** and admitted bodies **3,385 → 3,386 (+1)**, with no losses. The 15,341-unit C++ scan finds 12 loads in three functions; two remain blocked by unresolved imports. Eight paired relinks recover both stack refusals, and normal linkage reproduces the accepted ELF. All **8,256 separate native/eBPF KVM comparisons** and compiler controls pass. The larger typed-pointer and scalar-dereference classes remain; the caller execution fixture is excluded for an existing argument-packing mismatch. Raw: `results/p-stack-aggregate-20261021/`. Kernel images and budgets are unchanged; the coverage image retains its legacy subprogram budget, so upstream-stock admission remains open. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=2,named_gain=1,KVM_pairs=8256,census_rows=len(census),native_body_checks=native_diffs)))
if __name__=='__main__':main()
