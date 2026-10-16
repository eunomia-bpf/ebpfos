#!/usr/bin/env python3
"""Extract private-connection SQLite outcomes and scoped kernel execution."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from budget_report import median, percentile, rows, text, write

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--raw', type=Path, required=True)
    a = p.parse_args()
    labels = {r['function']: r for r in rows(a.raw/'cohort-labels.csv.gz')}
    outcomes, checks, events, batches, method, final, admissions = [], [], [], [], [], [], []
    jobs, requests, loads, switches, gaps, refusals, sql_stats, overlap, calls, misses = [], [], [], [], [], [], [], [], [], []
    entries, hashes, outputs = {}, defaultdict(set), defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm = command.name.removesuffix('-command.json.gz'); root = command.parent/arm
        key = dict(group=str(command.parent.relative_to(a.raw)), arm=arm)
        image = json.loads(text(command))['image_sha256']; rc = int(text(root/'controller.rc.gz'))
        if 'initial-default-wal' in command.parts:
            assert rc == 8 and 'database is locked' in text(root/'controller.log.gz')
            outcomes.append(dict(**key, status='native-default-wal-refused', controller_rc=rc, candidate_functions=len(rows(root/'coverage.csv.gz')), installed_entries=0, entry_checks=0, image_sha256=image))
            continue
        s = json.loads(text(root/'summary.json.gz')); assert rc == s['errors'] == 0
        assert [text(root/('clock-'+phase+'.gz')).strip() for phase in ['before', 'after']] == ['tsc', 'tsc']
        bs = rows(root/'entry-bytes.csv.gz'); assert all(r['matched']=='1' for r in bs)
        outcomes.append(dict(**key, status='complete', controller_rc=rc, candidate_functions=s['functions'], installed_entries=0 if s['native'] else s['functions'], entry_checks=len(bs), image_sha256=image))
        for r in rows(root/'checks.csv.gz'):
            assert r['passed']=='1', (root,r)
            if not r['check'].startswith('read-native'): checks.append(dict(**key, **r))
        ms = rows(root/'live-records-sqlite-method.csv.gz'); assert len(ms)==1
        assert ms[0]['vfs']=='unix-none' and ms[0]['journal_mode']=='delete'
        method.append(dict(**key, **ms[0]))
        fs = rows(root/'live-records-sqlite-final.csv.gz'); assert len(fs)==1
        assert fs[0]['row_updates']=='1163271' and fs[0]['sql_transactions']=='4551'
        assert fs[0]['integrity_and_reopen_ok']=='1' and fs[0]['remaining_files']=='0'
        final.append(dict(**key, **fs[0])); hashes['final'].add(fs[0]['checksum'])
        es = rows(root/'live-records.csv.gz')
        assert len({r['pid'] for r in es})==len({r['arena'] for r in es})==1
        for r in es:
            assert r['data_ok']=='1' and r['snapshots']=='0'
            record = dict(**key, **r)
            for old, new in [('transactions','row_updates'), ('arena','connection_identity'), ('vmas','process_vmas'), ('remaining','remaining_database_files')]:
                record[new] = record.pop(old)
            record.pop('snapshots'); events.append(record)
            hashes[r['label'], r['sequence']].add((r['transactions'], r['checksum']))
            if r['label']=='batch':
                batches.append(dict(**record, batch_row_updates=16384, batch_sql_transactions=64,
                                    ns_per_row_update=(int(r['end_ns'])-int(r['begin_ns']))/16384,
                                    ns_per_sql_transaction=(int(r['end_ns'])-int(r['begin_ns']))/64))
        before = next(r for r in es if r['label']=='rollback-opened')
        restored = next(r for r in es if r['label']=='after-code-rollback')
        assert before['checksum']==restored['checksum'] and before['transactions']==restored['transactions']
        assert restored['active_version']=='0'
        transactions = rows(root/'live-records-sqlite-transactions.csv.gz'); assert len(transactions)==4551
        assert sum(int(r['last_update'])-int(r['first_update'])+1 for r in transactions)==1163271
        for r in transactions: assert int(r['duration_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
        change = rows(root/'switch.csv.gz'); requests.extend(dict(**key, **r) for r in change)
        loaded = [r for r in change if r['step'].startswith('loaded-switch-')]
        changed = [r for r in loaded if r['from']!=r['to']]
        if loaded:
            values = [int(r['duration_ns']) for r in changed]
            switches.append(dict(**key, loaded_requests=len(loaded), compiled_retargets=len(changed), unchanged_requests=len(loaded)-len(changed), median_ns=median(values), maximum_ns=max(values)))
        for phase, sequence in sorted({(r['phase'],r['sequence']) for r in transactions}):
            rs = [r for r in transactions if (r['phase'],r['sequence'])==(phase,sequence)]
            values = [int(r['duration_ns']) for r in rs]
            sql_stats.append(dict(**key, phase=phase, sequence=sequence, sql_transactions=len(values), row_updates=sum(int(r['last_update'])-int(r['first_update'])+1 for r in rs), median_ns=median(values), p99_ns=percentile(values,.99), maximum_ns=max(values)))
        for request in loaded:
            lo, hi = int(request['begin_ns']),int(request['end_ns'])
            rs = [r for r in transactions if r['phase']=='stream' and int(r['begin_ns'])<hi and int(r['end_ns'])>=lo]
            overlap.append(dict(**key, step=request['step'], version_changed=int(request['from']!=request['to']), request_ns=request['duration_ns'], overlapping_sql_transactions=len(rs), maximum_overlap_sql_ns=max([int(r['duration_ns']) for r in rs],default='')))
        windows = [(int(r['begin_ns']),int(r['end_ns'])) for r in loaded]; intervals=defaultdict(list)
        for r in rows(root/'heartbeat.csv.gz'):
            end=int(r['actual_ns']); begin=end-int(r['gap_ns'])
            intervals['overlaps-switch' if any(begin<hi and end>=lo for lo,hi in windows) else 'outside-switch'].append(int(r['gap_ns']))
        for window, values in intervals.items(): gaps.append(dict(**key, window=window, samples=len(values), median_ns=median(values), p99_ns=percentile(values,.99), maximum_ns=max(values)))
        loads.extend(dict(**key,**r) for r in rows(root/'loads.csv.gz'))
        for r in rows(root/'workloads.csv.gz'):
            assert r['rc']=='0'; jobs.append(dict(**key,**r)); outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
        if not s['native']:
            assert "invalid mem access 'scalar'" in text(root/'faulty-replacement.verifier.gz')
            for version, label in [('1','first'),('2','second')]:
                export = next(r for r in rows(root/('is_mergeable_anon_vma-'+label+'.exports.csv.gz')) if r['function']=='is_mergeable_anon_vma')
                admissions.append(dict(**key,version=version,root_jit_bytes=export['jit_bytes']))
        for r in rows(root/'live-records-refusals.csv.gz'):
            assert r['admission_rc']=='-13' and r['active_version']==r['reported_state'] and r['entry_matched']=='1'
            assert "invalid mem access 'scalar'" in text(root/('live-records-faulty-'+r['sequence']+'.verifier.gz'))
            refusals.append(dict(**key,**r))
        obs = rows(root/'observer-misses.csv.gz'); misses.append(dict(**key, programs=len(obs), recursion_misses=sum(int(r['recursion_misses']) for r in obs)))
        if arm.endswith('-counted'):
            attachments = rows(root/'count-attachments.csv.gz'); assert all(r['rc']=='0' for r in attachments)
            assert len(attachments)==272*(1 if s['native'] else 2)
            cs = rows(root/'live-records-calls.csv.gz'); assert len(cs)==7*272*(1 if s['native'] else 2)
            for r in cs:
                assert r['lookup_rc']=='0' and int(r['after'])-int(r['before'])==int(r['calls'])>=0
                name=r['function']; label=labels[name]
                entries.setdefault(name,dict(function=name,module=label['module'],canonical_BusyBox_member=int(label['canonical_BusyBox_member'] in ['True','1']),native_batch_calls=0,original_batch_calls=0,revised_batch_calls=0,restored_compiled_calls=0))
                which='native' if s['native'] else 'original' if r['observed_version']=='1' else 'revised'
                if r['sequence']=='6' and not s['native']: entries[name]['restored_compiled_calls']+=int(r['calls'])
                else: entries[name][which+'_batch_calls']+=int(r['calls'])
                if int(r['calls']) or name=='is_mergeable_anon_vma': calls.append(dict(**key,**r))
            for r in rows(root/'hits.csv.gz'):
                if r['function']=='is_mergeable_anon_vma': calls.append(dict(**key,sequence='phase-'+r['phase']+'-cpu-'+r['cpu'],active_version='',observed_version=r['version'],function=r['function'],before='',after='',calls=r['entries'],lookup_rc=''))
    assert len({r['image_sha256'] for r in outcomes})==1
    assert all(len(v)==1 for v in hashes.values()) and all(len(v)==1 for v in outputs.values())
    benefit=[]
    for group in sorted({r['group'] for r in batches}):
        rs=[r for r in batches if r['group']==group]; item=dict(group=group)
        for arm, version, name in [('native','1','native_original_order'),('native','2','native_revised_order'),('compiled','1','original'),('compiled','2','revised'),('compiled','0','restored')]:
            selected=[r for r in rs if r['arm'].startswith(arm) and r['requested_version']==version]
            item[name+'_samples']=len(selected); item[name+'_ns_per_row_update']=median([r['ns_per_row_update'] for r in selected])
        item['revised_over_original']=item['revised_ns_per_row_update']/item['original_ns_per_row_update']; benefit.append(item)
    ratios=[]
    for group, job in sorted({(r['group'],r['workload']) for r in jobs}):
        rs=[r for r in jobs if (r['group'],r['workload'])==(group,job)]; native=[int(r['duration_ns']) for r in rs if r['version']=='0']
        for version in ['1','2']:
            values=[int(r['duration_ns']) for r in rs if r['version']==version]
            ratios.append(dict(group=group,workload=job,version=version,native_samples=len(native),compiled_samples=len(values),native_median_ns=median(native),compiled_median_ns=median(values),compiled_over_native=median(values)/median(native)))
    modules=[]
    for module in sorted({r['module'] for r in entries.values()}):
        rs=[r for r in entries.values() if r['module']==module]
        modules.append(dict(module=module,installed=len(rs),native_worker_observed=sum(r['native_batch_calls']>0 for r in rs),compiled_worker_observed=sum(r['original_batch_calls']+r['revised_batch_calls']>0 for r in rs)))
    for name,data in [('coverage/sqlite-entries.csv',list(entries.values())),('coverage/sqlite-modules.csv',modules),('coverage/sqlite-calls.csv',calls),('coverage/sqlite-misses.csv',misses),('overhead/sqlite-workloads.csv',jobs),('overhead/sqlite-ratios.csv',ratios),('overhead/sqlite-transactions.csv',sql_stats),('safety/sqlite-completions.csv',outcomes),('safety/sqlite-checks.csv',checks),('safety/sqlite-admissions.csv',admissions),('safety/sqlite-refusals.csv',refusals),('safety/sqlite-database.csv',final),('switching/sqlite-requests.csv',requests),('switching/sqlite-summary.csv',switches),('switching/sqlite-loads.csv',loads),('switching/sqlite-overlap.csv',overlap),('switching/sqlite-disruption.csv',gaps),('usefulness/sqlite-events.csv',events),('usefulness/sqlite-batches.csv',batches),('usefulness/sqlite-benefit.csv',benefit),('usefulness/sqlite-method.csv',method)]:write(HERE/name,data)
    print(json.dumps(dict(outcomes=outcomes,fixed_jobs=len(jobs),row_updates=sum(int(r['row_updates']) for r in final),sql_transactions=sum(int(r['sql_transactions']) for r in final),entry_checks=sum(r['entry_checks'] for r in outcomes),active_refusals=len(refusals),benefit=benefit,modules=modules,memory_predicate=entries.get('is_mergeable_anon_vma')),indent=2))


if __name__=='__main__': main()
