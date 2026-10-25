"""Extract actual admissions, application outputs, prices and decisions."""
from pathlib import Path
import gzip
import json
import re
import statistics
import sys

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report,rows,table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked


def readback(raw,out):
    raw,out=Path(raw),Path(out);previous=set(out.rglob('*.csv'));application=[];functional=[];loads=[];bodies=[];future=[];ordinary=[];ordinary_pairs=[];attempts=[]
    sys.path.insert(0,str(HERE));from run import check_outputs
    boots=0
    for group in ['preflight','main']:
        parent=raw/group
        if not(parent/'consumed-inputs.zip').exists():continue
        destination=out/'preflight'if group=='preflight'else out
        result=report(parent,destination);boots+=result['boots']
        decisions=table_rows(destination,'measurement-decisions')
        for boot in sorted((parent/'kvm').iterdir()):
            if not boot.is_dir():continue
            arm=boot.name;checked=check_outputs(parent,arm);functional.extend(dict(group=group,**r)for r in checked)
            jobs=rows(boot/'measurement-jobs.csv.gz');decision=next(d for d in decisions if d['arm']==arm)
            rounds=1 if group=='preflight'else 4;samples=1 if group=='preflight'else 8
            f=[j for j in jobs if j['round']==str(rounds)]
            assert len(f)==(8 if group=='preflight'else 512)and all(j['variant']==('proposal'if decision['keep']=='1'else'native')for j in f)
            future.append(dict(group=group,boot=arm,jobs=len(f),proposal_jobs=len(f)if decision['keep']=='1'else 0,native_jobs=0 if decision['keep']=='1'else len(f),keep=decision['keep']))
            host=json.loads(gzip.decompress((parent/(arm+'-host.json.gz')).read_bytes()))
            attempts.append(dict(group=group,boot=arm,host_elapsed_ns=host['elapsed_ns'],clock=host['clock'],scope='whole boot/work/export; not switch pause or decision-only cost'))
            per_job={}
            for item in checked:
                if item['workload']!='permission-cost':continue
                ns=int(item['output'].split()[2])/8192;per_job[item['job']]=ns
                ordinary.append(dict(group=group,boot=arm,job=item['job'],variant=item['variant'],ns_per_call=ns,
                    scope='8192 ordinary access syscalls including path walk; not isolated groups_search or binding cost'))
            for rnd in range(rounds):
                population={v:[j for j in jobs if j['round']==str(rnd)and j['workload']=='permission-cost'and j['variant']==v and j['warmup']=='0']for v in ['native','original','proposal']}
                for i,p in enumerate(population['proposal']):
                    n=min(per_job[j['job']]for j in population['native'][i::samples]);o=per_job[population['original'][i]['job']];v=per_job[p['job']]
                    ordinary_pairs.append(dict(group=group,boot=arm,round=rnd,sample=i,native_ns=n,original_ns=o,proposal_ns=v,unchanged_over_native=o/n,proposal_over_native=v/n))
            if not arm.startswith('native'):
                ll=sorted((boot/'server').glob('candidate*.load-attempts.csv.gz'));assert len(ll)==2
                for path in ll:
                    for row in rows(path):
                        assert row['load_rc']=='0';loads.append(dict(group=group,boot=arm,file=path.name,**row))
                for path in sorted((boot/'server').glob('candidate*.verifier.gz')):
                    named=re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",gzip.decompress(path.read_bytes()).decode())
                    # A root checked through its complete load need not print
                    # the global "safe for any args" line. Do not fabricate it.
                    exports=rows(path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz')))
                    assert any(r['function']=='groups_search'and int(r['jit_bytes'])>0 for r in exports)
                    bodies.extend(dict(group=group,boot=arm,file=path.name,subprogram=n,function=name,own_body_admitted=1)for n,name in named)
            if group=='main':
                pairs=[p for p in table_rows(destination,'measurement-contrasts')if p['arm']==arm]
                application.append(dict(boot=arm,native_gain_percent=statistics.median(100*(1-int(p['proposal_ns'])/int(p['native_ns']))for p in pairs),
                    conservative_gain_percent=100*float(decision['median_gain']),wins=decision['wins'],samples=decision['samples'],keep=decision['keep'],
                    charged_seconds=int(decision['charged_cost_ns'])/1e9,projected_credit_seconds=float(decision['projected_credit_ns'])/1e9))
    counters=rows(raw/'preflight/kvm/counted/server/call-counts.csv.gz')
    assert counters and all(r['function']=='groups_search'for r in counters)
    compiled_entries=sum(int(r['calls'])for r in counters)
    assert all(r['rc']=='0'for r in rows(raw/'preflight/kvm/counted/server/sample-attachments.csv.gz'))
    assert all(r['recursion_misses']=='0'for r in rows(raw/'preflight/kvm/counted/server/sample-misses.csv.gz'))
    table(out,'engagement',[dict(**r,scope='aggregate version entries during counted preflight; not exact per-job attribution')for r in counters])
    if not compiled_entries:
        for row in ordinary+ordinary_pairs:row['scope']='zero compiled engagement; native-path timing diagnostic only, no compiled/application/binding cost credit'
    for name,values in [('application-summary',application),('functional',functional),('loads',loads),('per-subprogram',bodies),('future',future),('ordinary',ordinary),('ordinary-pairs',ordinary_pairs),('attempts',attempts)]:table(out,name,values)
    ordinary_summary=[]
    for group,boot in sorted({(p['group'],p['boot'])for p in ordinary_pairs}):
        pairs=[p for p in ordinary_pairs if p['group']==group and p['boot']==boot]
        ordinary_summary.append(dict(group=group,boot=boot,pairs=len(pairs),unchanged_over_native=statistics.median(p['unchanged_over_native']for p in pairs),proposal_over_native=statistics.median(p['proposal_over_native']for p in pairs),
            scope='ordinary syscall loop, not binding-only cost'if compiled_entries else'zero compiled engagement; native-path timing diagnostic only'))
    table(out,'ordinary-summary',ordinary_summary)
    prices=[r for r in application if r['boot'].startswith('priced')]
    eligible=compiled_entries>0
    table(out,'progress',[dict(phase='complete: no application engagement'if not eligible else'complete'if len(prices)==3 else'actual measured prefix',
        actual_KVM_boots=boots+int((raw/'failed-preflight-0').exists()),eligible_KVM_boots=boots,priced_copies=len(prices),compiled_entries=compiled_entries,
        eligible_for_pricing=int(eligible),keeps=sum(int(r['keep'])for r in prices),new_source_variants=1,new_linked_names=0)])
    paragraph='\n<!-- ACTUAL GROUP SEARCH -->\n'+f'Actual KVM boots: {boots}; probe-free prices: {len(prices)}/3. '
    paragraph+='[All outputs](functional.csv), [actual loads](loads.csv), [named bodies](per-subprogram.csv), [entry counts](engagement.csv) and [actual future choices](future.csv).\n'
    if not eligible:paragraph+='\n**Stopped before pricing: zero compiled entries despite both successful entry activations.** All38 counted jobs validate, including8 actual native future jobs. Native in_group_p/in_egroup_p contain the binary search inline; patching the separate groups_search symbol does not replace those copies. No application gain, ordinary-call cost, keep or new witness is credited. No primary guest is launched.\n'
    for r in prices:paragraph+=f'\n{r["boot"]}: native benefit {r["native_gain_percent"]:.3f}%, conservative benefit {r["conservative_gain_percent"]:.3f}%, {r["wins"]}/{r["samples"]} qualifying wins; '+('keep'if r['keep']=='1'else'rollback')+f'; charge {r["charged_seconds"]:.3f}s / projected credit {r["projected_credit_seconds"]:.3f}s.\n'
    paragraph+='\nGlobal internal-helper replacement, not per-process private selection. No new linked name; same inherited L1 limits. Archive equality and denial controls are bounded differential checks, not a semantic-equivalence proof. Application,8192-call access loop and API wall remain separate; no isolated binding or global pause price.\n<!-- END ACTUAL GROUP SEARCH -->\n'
    with locked(ROOT)as phase:
        path=out/'analysis.md';text=path.read_text();a,b='<!-- ACTUAL GROUP SEARCH -->','<!-- END ACTUAL GROUP SEARCH -->'
        if a in text:
            before,rest=text.split(a,1);_,after=rest.split(b,1);text=before.rstrip()+paragraph+after
        else:text+=paragraph
        path.write_text(text)
        submit_locked(ROOT,phase,[p for p in out.rglob('*')if p.is_file()and p.suffix in {'.py','.c','.md','.csv','.json'}],removed=previous-set(out.rglob('*.csv')),
            note=f'WK actual groups_search/GNUtar prefix: {boots}KVM,{len(prices)}/3prices; outputs,denial,real global bodies,actualfuture choices retained;0newnames.')
    return dict(boots=boots,prices=len(prices),eligible_for_pricing=eligible)


if __name__=='__main__':
    state=json.loads((ROOT/'.build/wk-whole-kernel/group-search-agent-current.json').read_text());print(json.dumps(readback(state['raw'],HERE)))
