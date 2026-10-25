"""Keep GNU id outputs, matched prices, full costs and decisions separate."""
from pathlib import Path
import gzip,json,statistics,sys
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import report,rows,table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked


def readback(raw,out):
    raw,out=Path(raw),Path(out);previous=set(out.rglob('*.csv'));boots=0;functional=[];ordinary=[];pairs=[];future=[];loads=[];application=[];attempts=[]
    sys.path.insert(0,str(HERE));from run import check_outputs
    for group in ['preflight','main']:
        parent=raw/group
        if not(parent/'consumed-inputs.zip').exists():continue
        target=out/'preflight'if group=='preflight'else out;summary=report(parent,target);boots+=summary['boots']
        for boot in sorted((parent/'kvm').iterdir()):
            if not boot.is_dir():continue
            arm=boot.name;check_outputs(parent,arm);jobs=rows(boot/'measurement-jobs.csv.gz');dec=next(r for r in table_rows(target,'measurement-decisions')if r['arm']==arm)
            rounds=1 if group=='preflight'else 4;samples=1 if group=='preflight'else 8
            future_jobs=[j for j in jobs if j['round']==str(rounds)];assert len(future_jobs)==(8 if group=='preflight'else 1024)
            assert all(j['variant']==('proposal'if dec['keep']=='1'else'native')for j in future_jobs)
            future.append(dict(group=group,boot=arm,jobs=len(future_jobs),actual_proposal_jobs=len(future_jobs)if dec['keep']=='1'else 0,
                actual_native_jobs=0 if dec['keep']=='1'else len(future_jobs),native_peer_jobs=len(future_jobs),keep=dec['keep']))
            host=json.loads(gzip.decompress((parent/(arm+'-host.json.gz')).read_bytes()));attempts.append(dict(group=group,boot=arm,**host))
            selected={}
            for j in jobs:
                if j['workload']=='gnu-id':functional.append(dict(group=group,boot=arm,job=j['job'],variant=j['variant'],groups=4097,selected_output_match=1,native_peer_output_match=1))
                else:
                    assert j['workload']=='ordinary-getgroups'
                    for role,suffix in [('selected','-calls.csv.gz'),('native-peer','-peer-calls.csv.gz')]:
                        rr=rows(boot/('job-'+j['job']+suffix));assert len(rr)==1;row=rr[0]
                        assert row['calls']=='512'and row['groups']=='4097'and row['errors']=='0'and row['clock']=='CLOCK_MONOTONIC'
                        value=int(row['elapsed_ns'])/512
                        ordinary.append(dict(group=group,boot=arm,job=j['job'],variant=j['variant'],role=role,ns_per_call=value,scope='complete512-call syscall loop; not isolated binding',**row))
                        if role=='selected':selected[j['job']]=value
            for rnd in range(rounds):
                pop={v:[j for j in jobs if j['workload']=='ordinary-getgroups'and j['round']==str(rnd)and j['warmup']=='0'and j['variant']==v]for v in ['native','original','proposal']}
                for i,p in enumerate(pop['proposal']):
                    n=min(selected[j['job']]for j in pop['native'][i::samples]);o=selected[pop['original'][i]['job']];v=selected[p['job']]
                    pairs.append(dict(group=group,boot=arm,round=rnd,sample=i,native_ns=n,original_ns=o,proposal_ns=v,unchanged_over_native=o/n,proposal_over_native=v/n))
            if not arm.startswith('native'):
                ll=sorted((boot/'server').glob('candidate*.load-attempts.csv.gz'));assert len(ll)==2
                for path in ll:
                    for row in rows(path):assert row['load_rc']=='0';loads.append(dict(group=group,boot=arm,file=path.name,**row))
            if group=='main':
                cc=[p for p in table_rows(target,'measurement-contrasts')if p['arm']==arm];assert len(cc)==32
                application.append(dict(boot=arm,native_gain_percent=statistics.median(100*(1-int(p['proposal_ns'])/int(p['native_ns']))for p in cc),
                    conservative_gain_percent=100*float(dec['median_gain']),wins=dec['wins'],samples=dec['samples'],keep=dec['keep'],
                    charged_seconds=int(dec['charged_cost_ns'])/1e9,projected_credit_seconds=float(dec['projected_credit_ns'])/1e9))
    # Common task reader already checks serial-job version entries and zero
    # native/peer hits; retain that evidence rather than re-inventing a counter.
    engagement=table_rows(out/'preflight','measurement-task-engagement');assert engagement
    summary=[]
    for group,boot in sorted({(p['group'],p['boot'])for p in pairs}):
        pp=[p for p in pairs if p['group']==group and p['boot']==boot];summary.append(dict(group=group,boot=boot,pairs=len(pp),unchanged_over_native=statistics.median(p['unchanged_over_native']for p in pp),proposal_over_native=statistics.median(p['proposal_over_native']for p in pp)))
    for name,values in [('functional',functional),('ordinary',ordinary),('ordinary-pairs',pairs),('ordinary-summary',summary),('future',future),('loads',loads),('application-summary',application),('attempts',attempts)]:table(out,name,values)
    prices=[r for r in application if r['boot'].startswith('priced')]
    table(out,'progress',[dict(stage='complete'if len(prices)==3 else'actual prefix',actual_KVM_boots=boots,priced_copies=len(prices),keeps=sum(int(r['keep'])for r in prices),new_source_variants=0,new_linked_names=0)])
    paragraph='\n<!-- ACTUAL GNU ID -->\n'+f'Actual GNUid KVM boots: {boots}; probe-free prices: {len(prices)}/3. '
    paragraph+='[Prices](application-summary.csv), [full-vector outputs](functional.csv), [real loads](loads.csv), [counted serial-job entries](preflight/measurement-task-engagement.csv), [ordinary loops](ordinary-summary.csv) and [actual future choices](future.csv).\n'
    for r in prices:paragraph+=f'\n{r["boot"]}: native benefit {r["native_gain_percent"]:.3f}%, conservative benefit {r["conservative_gain_percent"]:.3f}%, {r["wins"]}/32 wins; '+('keep'if r['keep']=='1'else'rollback')+f'; charge {r["charged_seconds"]:.3f}s / credit {r["projected_credit_seconds"]:.3f}s.\n'
    paragraph+='\nApplication, ordinary syscall loop andcooperative selection API are separate scopes. No isolated binding price,whole-machine pause,private inner-helper selection necessity ornet experiment profit isclaimed. Existing source variant;0new targets/names credited. Earlier unsuccessful target exploration remains charged.\n<!-- END ACTUAL GNU ID -->\n'
    with locked(ROOT)as phase:
        path=out/'analysis.md';text=path.read_text();a,b='<!-- ACTUAL GNU ID -->','<!-- END ACTUAL GNU ID -->'
        if a in text:before,rest=text.split(a,1);_,after=rest.split(b,1);text=before.rstrip()+paragraph+after
        else:text+=paragraph
        path.write_text(text);submit_locked(ROOT,phase,[p for p in out.rglob('*')if p.is_file()and p.suffix in {'.py','.c','.md','.csv','.json'}],removed=previous-set(out.rglob('*.csv')),
            note=f'WK GNUid actual prefix: {boots}KVM,{len(prices)}/3prices; common per-job task entry checks,complete4097-GID selected/peer outputs andfixed gates retained;0newnames.')
    return dict(boots=boots,prices=len(prices))


if __name__=='__main__':
    state=json.loads((ROOT/'.build/wk-whole-kernel/accounting-gnu-id-current.json').read_text());print(json.dumps(readback(state['raw'],HERE)))
