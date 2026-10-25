"""Read real guest output and common decisions without choosing outcomes."""
from pathlib import Path
import gzip
import json
import statistics
import sys
import hashlib
import zipfile
from contextlib import nullcontext

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measure.measurement import report, rows, table, table_rows
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
from publication import locked, submit_locked


def readback(raw, out, *, publish=True):
    raw, out = Path(raw), Path(out)
    previous_csvs=set(out.rglob('*.csv'))
    pilot = report(raw/'preflight', out/'preflight')
    main = report(raw/'main', out) if (raw/'main/consumed-inputs.zip').exists() else dict(boots=0, jobs=0)
    if (raw/'main/consumed-inputs.zip').exists():
        with zipfile.ZipFile(raw/'main/consumed-inputs.zip') as archive:
            table(out,'primary-inputs',[dict(name=n[6:],bytes=len(archive.read(n)),
                sha256=hashlib.sha256(archive.read(n)).hexdigest(),scope='exact primary consumed archive; initial preparation/counted cost input differs')
                for n in sorted(archive.namelist()) if n.startswith('build/')])
    decisions = table_rows(out, 'measurement-decisions')
    application, future, functional, ordinary, loads, attempts, call_pairs, call_summary = [], [], [], [], [], [], [], []
    for group, parent in [('preflight', raw/'preflight'), ('main', raw/'main')]:
        if not (parent/'kvm').exists(): continue
        for boot in sorted((parent/'kvm').iterdir()):
            if not boot.is_dir(): continue
            arm = boot.name
            jobs = rows(boot/'measurement-jobs.csv.gz')
            elapsed=json.loads(gzip.decompress((parent/(arm+'-host.json.gz')).read_bytes()))
            attempts.append(dict(group=group,boot=arm,eligible=1,actual_KVM_boots=1,
                host_elapsed_ns=elapsed['elapsed_ns'],clock=elapsed['clock'],
                scope='complete guest/boot/transport wall; not isolated switch time or decision charge'))
            app_jobs = [j for j in jobs if j['workload']=='python-credentials']
            for j in app_jobs:
                for role, suffix in [('selected','.log.gz'),('native-peer','-peer.log.gz')]:
                    value = gzip.decompress((boot/('job-'+j['job']+suffix)).read_bytes())
                    assert value == b'256 4097 8390656\n'
                functional.append(dict(group=group, boot=arm, job=j['job'], variant=j['variant'],
                    requests_per_process=256, vectors_checked=512, groups=4097,
                    selected_and_peer_output_match=1))
            for j in jobs:
                if j['workload']!='ordinary-getgroups': continue
                for role, suffix in [('selected','-calls.csv.gz'),('native-peer','-peer-calls.csv.gz')]:
                    records = rows(boot/('job-'+j['job']+suffix)); assert len(records)==1
                    row=records[0]
                    assert row['calls']=='512' and row['groups']=='4097' and row['errors']=='0'
                    assert row['clock']=='CLOCK_MONOTONIC'
                    ordinary.append(dict(group=group, boot=arm, role=role, job=j['job'], variant=j['variant'],
                        ns_per_call=int(row['elapsed_ns'])/512, scope='ordinary aligned syscall loop, not isolated binding cost', **row))
            local_out = out/'preflight' if group=='preflight' else out
            decision = next(d for d in table_rows(local_out,'measurement-decisions') if d['arm']==arm)
            rounds = 1 if group=='preflight' else 4
            selected={r['job']:r for r in ordinary if r['group']==group and r['boot']==arm and r['role']=='selected'}
            samples=1 if group=='preflight' else 8
            for round_number in range(rounds):
                population={v:[j for j in jobs if j['workload']=='ordinary-getgroups' and j['round']==str(round_number)
                    and j['variant']==v and j['warmup']=='0'] for v in ['native','original','proposal']}
                duration=lambda j:float(selected[j['job']]['ns_per_call'])
                for i,p in enumerate(population['proposal']):
                    n=min(duration(j) for j in population['native'][i::samples])
                    o=duration(population['original'][i]); value=duration(p)
                    call_pairs.append(dict(group=group,boot=arm,round=round_number,sample=i,
                        native_ns_per_call=n,unchanged_ns_per_call=o,proposal_ns_per_call=value,
                        unchanged_over_native=o/n,proposal_over_native=value/n))
            matched=[p for p in call_pairs if p['group']==group and p['boot']==arm]
            call_summary.append(dict(group=group,boot=arm,pairs=len(matched),
                unchanged_over_native=statistics.median(p['unchanged_over_native'] for p in matched),
                proposal_over_native=statistics.median(p['proposal_over_native'] for p in matched),
                scope='matched 512-call aligned ordinary loop including syscall path and user loop; not binding-only cost'))
            f = [j for j in app_jobs if j['round']==str(rounds)]
            assert len(f)==(8 if group=='preflight' else 1024)
            assert all(j['variant']==('proposal' if decision['keep']=='1' else 'native') for j in f)
            future.append(dict(group=group, boot=arm, kept=decision['keep'], jobs=len(f),
                actual_proposal_jobs=len(f) if decision['keep']=='1' else 0,
                actual_native_jobs=0 if decision['keep']=='1' else len(f), native_peer_jobs=len(f)))
            if arm.startswith('native'): continue
            load_attempts=sorted((boot/'server').glob('candidate*.load-attempts.csv.gz'))
            assert len(load_attempts)==2
            for path in load_attempts:
                for row in rows(path):
                    assert row['load_rc']=='0'
                    loads.append(dict(group=group, boot=arm, file=path.name, **row))
    for d in decisions:
        pairs=[r for r in table_rows(out,'measurement-contrasts') if r['arm']==d['arm'] and r['workload']=='python-credentials']
        assert len(pairs)==32
        application.append(dict(boot=d['arm'], native_gain_percent=statistics.median(100*(1-int(p['proposal_ns'])/int(p['native_ns'])) for p in pairs),
            conservative_gain_percent=100*float(d['median_gain']), wins=d['wins'], samples=d['samples'],
            keep=d['keep'], charged_seconds=int(d['charged_cost_ns'])/1e9,
            projected_credit_seconds=float(d['projected_credit_ns'])/1e9,
            scope='full CPython provided-client job, native/unchanged comparisons; native-only arms are shams'))
    for name, values in [('application-summary',application),('future',future),('functional',functional),
                         ('ordinary',ordinary),('loads',loads),('ordinary-pairs',call_pairs),
                         ('ordinary-summary',call_summary),('attempts',attempts)]: table(out,name,values)
    costs=table_rows(out,'charged-preparation')
    if costs:
        measured_setup=int(costs[0]['current_preparation_ns'])
        table(out,'study-costs',[dict(current_setup_and_failed_control_ns=measured_setup,
            eligible_KVM_host_wall_ns=sum(int(r['host_elapsed_ns']) for r in attempts),
            measured_study_wall_lower_bound_ns=measured_setup+sum(int(r['host_elapsed_ns']) for r in attempts),
            clock='CLOCK_MONOTONIC',
            scope='measured setup/rebuild/failed boot once plus all eligible complete boot/qualification/future/export rounds; excludes untimed source/reader work and historical RT construction; not time-to-decision or isolated switch cost')])
    prices=[r for r in application if r['boot'].startswith('priced')]
    failures=table_rows(out,'setup-refusals')
    failed_boots=sum(int(r['actual_KVM_boots']) for r in failures)
    table(out, 'progress', [dict(stage='complete' if len(prices)==3 else 'measured prefix; remaining arms pending',
        actual_KVM_boots=pilot['boots']+main['boots']+failed_boots, eligible_KVM_boots=pilot['boots']+main['boots'], failed_KVM_boots=failed_boots, priced_copies=len(prices),
        keeps=sum(int(r['keep']) for r in prices), new_linked_names=0, new_source_variants=0)])
    paragraph='\n<!-- ACTUAL INTERPRETER READBACK -->\n'
    paragraph+=f'Eligible KVM boots: {pilot["boots"]+main["boots"]}, plus {failed_boots} retained failed boots; probe-free prices: {len(prices)}/3. '
    paragraph+='[All decisions](application-summary.csv), [actual future jobs](future.csv), [full-vector checks](functional.csv), [real loads](loads.csv), [ordinary loops](ordinary.csv).\n'
    for r in prices:
        paragraph+=(f'\n{r["boot"]}: native gain {r["native_gain_percent"]:.3f}%, conservative gain '
            f'{r["conservative_gain_percent"]:.3f}%, {r["wins"]}/32 qualifying wins; '
            f'{"keep" if r["keep"]=="1" else "rollback"}; charge {r["charged_seconds"]:.3f}s / '
            f'projected credit {r["projected_credit_seconds"]:.3f}s.\n')
    paragraph+='\nNo additional target or linked name is credited. CLOCK_MONOTONIC prices include interpreter allocation and full-vector validation; ordinary and API walls do not isolate binding or whole-machine pause. Primary futures are observed deployment choices, not matched counterfactual savings.\n<!-- END ACTUAL INTERPRETER READBACK -->\n'
    with (locked(ROOT) if publish else nullcontext(None)) as phase:
        path=out/'analysis.md'; text=path.read_text()
        if len(prices)==3:
            text=text.replace('Preparation only; no application benefit or keep is claimed.',
                              'All three priced copies are complete; the actual decisions, costs and future choices are reported below.')
        a,b='<!-- ACTUAL INTERPRETER READBACK -->','<!-- END ACTUAL INTERPRETER READBACK -->'
        if a in text:
            before,rest=text.split(a,1); _,after=rest.split(b,1); text=before.rstrip()+paragraph+after
        else: text+=paragraph
        path.write_text(text)
        if publish:
            submit_locked(ROOT,phase,[p for p in out.rglob('*') if p.is_file() and p.suffix in {'.py','.csv','.json','.md'}],
                removed=previous_csvs-set(out.rglob('*.csv')),
                note=f'WK interpreter accounting actual prefix: {pilot["boots"]+main["boots"]} KVM boots,{len(prices)}/3 prices; all ordered vectors/actual futures checked,0newnames. Costs/native/unchanged gates retained.')
    return dict(prices=len(prices), boots=pilot['boots']+main['boots'])


if __name__=='__main__':
    state=json.loads((ROOT/'.build/wk-whole-kernel/accounting-python-current.json').read_text())
    print(json.dumps(readback(state['raw'],HERE)))
