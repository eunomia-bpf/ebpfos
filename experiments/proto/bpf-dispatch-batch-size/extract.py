#!/usr/bin/env python3
"""Extract raw samples and within-trial dispatch/batch comparisons."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def stats(values):
    values = sorted(values)
    assert len(values) == 101
    return dict(median=values[50], q25=values[25], q75=values[75], minimum=values[0], maximum=values[-1])


def paired(values):
    return dict(**stats(values), positive_pairs=sum(v > 0 for v in values))


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'timing.txt.gz').read_bytes()).decode()
    samples, inputs, permutations, admissions, native = [], [], [], [], []
    groups, baselines, expected = {}, {}, {}
    for line in raw.splitlines():
        if not line.startswith(('sample ', 'input ', 'permutation ', 'load ', 'nativecheck ')): continue
        row = dict(p.split('=', 1) for p in line.split()[1:])
        for k in list(row):
            if k not in ['cohort', 'distribution', 'style', 'dispatch', 'indices']: row[k] = int(row[k])
        if line.startswith('input '): inputs.append(row); continue
        if line.startswith('permutation '):
            indices = bytes.fromhex(row['indices'])
            assert len(indices) == 64 and set(indices) == set(range(64)) and row['phase'] == 0
            permutations.append(row); continue
        if line.startswith('load '): admissions.append(row); continue
        assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed']
        assert row['inputs_unchanged'] == row['length_unchanged'] == 1
        key = (row['cohort'], row['trial'])
        oracle_key = key + (row['distribution'], row['batch'])
        oracle = (row['expected'], row['expected_observed'])
        assert oracle_key not in expected or expected[oracle_key] == oracle
        expected[oracle_key] = oracle
        if line.startswith('nativecheck '):
            native.append(dict(cohort=row['cohort'], distribution=row['distribution'], batch=row['batch'], trial=row['trial'],
                expected_sum=row['expected'], expected_observed=row['expected_observed'], native_matched=1))
            continue
        case = (row['distribution'], row['batch'], row['style'], row['dispatch'])
        assert case not in groups.setdefault(key, {})
        groups[key][case] = row
        base = dict(cohort=row['cohort'], trial=row['trial'], cycles=row['cycles_base'], ticks=row['ticks_base'],
                    enabled=row['base_enabled'], running=row['base_running'])
        assert key not in baselines or baselines[key] == base
        baselines[key] = base
        compact = {k: row[k] for k in ['cohort', 'distribution', 'batch', 'style', 'dispatch', 'trial',
                                      'position', 'cycles', 'ticks', 'enabled', 'running']}
        compact['oracle_matched'] = 1
        samples.append(compact)
    assert len(samples) == report['record']['correct_batches'] == 7272
    assert len(native) == report['record']['native_batches'] == 1212
    assert len(inputs) == 256 and len(permutations) == len(baselines) == 202
    assert len(admissions) == 6 and all(r['rc'] == 0 for r in admissions)
    for (c, t, d, n), (total, observed) in expected.items():
        base_sum, base_observed = expected[(c, t, d, 64)]
        assert total == (base_sum * (n//64)) % (1<<64) and observed == base_observed
    timings, dispatch_rows, batch_rows, hint_batch, mismatch, mismatch_batch = [], [], [], [], [], []
    for cohort in ['zero', 'groups']:
        rounds = [groups[(cohort, t)] for t in range(101)]
        assert all(len(r) == 36 for r in rounds)
        for d in ['hot0', 'hot7']:
            for s in ['inline', 'shared']:
                for n in [64, 128, 256]:
                    for dispatch in ['tree', 'guard', 'hint']:
                        values = [r[(d, n, s, dispatch)] for r in rounds]
                        timings.append(dict(cohort=cohort, distribution=d, batch=n, style=s, dispatch=dispatch, samples=101,
                            source_steps_per_batch=0 if cohort == 'zero' else 112*n,
                            source_group8_calls_per_batch=14*n if cohort == 'groups' and s == 'shared' else 0,
                            **{'cycles_' + k: v for k,v in stats([(r['cycles']-r['cycles_base'])/n for r in values]).items()},
                            **{'ticks_' + k: v for k,v in stats([(r['ticks']-r['ticks_base'])/n for r in values]).items()},
                            negative_cycles=sum(r['cycles'] < r['cycles_base'] for r in values),
                            negative_ticks=sum(r['ticks'] < r['ticks_base'] for r in values),
                            multiplexed=sum(r['enabled'] != r['running'] for r in values)))
                    for left, right in [('guard','tree'), ('hint','guard'), ('hint','tree')]:
                        values = [(r[(d,n,s,left)]['cycles']-r[(d,n,s,right)]['cycles'])/n for r in rounds]
                        dispatch_rows.append(dict(cohort=cohort, distribution=d, batch=n, style=s,
                            comparison=left+'_minus_'+right, **paired(values)))
                for n in [128,256]:
                    for dispatch in ['tree','guard','hint']:
                        large = [r[(d,n,s,dispatch)] for r in rounds]
                        small = [r[(d,64,s,dispatch)] for r in rounds]
                        batch_rows.append(dict(cohort=cohort, distribution=d, style=s, dispatch=dispatch, batch=n, reference_batch=64,
                            baseline_coefficient_per_record_change=1/64-1/n,
                            **{'incremental_cycles_'+k:v for k,v in stats([(a['cycles']-b['cycles'])/(n-64) for a,b in zip(large,small)]).items()},
                            **{'adjusted_per_record_change_'+k:v for k,v in stats([
                                (a['cycles']-a['cycles_base'])/n - (b['cycles']-b['cycles_base'])/64
                                for a,b in zip(large,small)]).items()}))
                    def hint_cost(r, size, distribution=d):
                        return (r[(distribution,size,s,'hint')]['cycles']-r[(distribution,size,s,'guard')]['cycles'])/size
                    hint_batch.append(dict(cohort=cohort, distribution=d, style=s, batch=n, reference_batch=64,
                        comparison='large_minus_64_hint_cost', **paired([hint_cost(r,n)-hint_cost(r,64) for r in rounds])))
        for s in ['inline','shared']:
            def penalty(r,n):
                def hint_cost(d): return (r[(d,n,s,'hint')]['cycles']-r[(d,n,s,'guard')]['cycles'])/n
                return hint_cost('hot7')-hint_cost('hot0')
            for n in [64,128,256]:
                mismatch.append(dict(cohort=cohort, style=s, batch=n, comparison='hot7_minus_hot0_hint_cost',
                    **paired([penalty(r,n) for r in rounds])))
            for n in [128,256]:
                mismatch_batch.append(dict(cohort=cohort, style=s, batch=n, reference_batch=64,
                    comparison='large_minus_64_mismatch_cost', **paired([penalty(r,n)-penalty(r,64) for r in rounds])))
    functions, loads = [], []
    for load in admissions:
        name = load['style']; meta = report['jit'][name]; fn = meta['functions']
        dispatch, style = name.split('_')
        assert {f['name'] for f in fn} == {name+'_entry', *[style+'_rec'+str(i) for i in range(8)],
                                         *(['shared_group8'] if style == 'shared' else [])}
        for i,f in enumerate(fn):
            end = fn[i+1]['bpf_offset'] if i+1<len(fn) else meta['translated_slots']
            functions.append(dict(entry=name, name=f['name'], translated_slots=end-f['bpf_offset'],
                                  jit_bytes=f['bytes'], address=f['address']))
        loads.append(dict(entry=name, rc=load['rc'], errno=load['errno'], translated_slots=meta['translated_slots'],
            jit_bytes=meta['jit_bytes'], entry_jit_bytes=fn[0]['bytes'], **report['verification'][name]['statistics'][-1]))
    execution = [dict(kvm_runs=1, stock_admissions=6, bpf_timed_batches=len(samples), native_untimed_batches=len(native),
        native_timed_batches=0, records_per_batch='64;128;256', warmups=4, records_per_warmup=256,
        negative_cycles=sum(r['cycles']<baselines[(r['cohort'],r['trial'])]['cycles'] for r in samples),
        negative_ticks=sum(r['ticks']<baselines[(r['cohort'],r['trial'])]['ticks'] for r in samples),
        multiplexed=sum(r['enabled']!=r['running'] for r in samples),
        baseline_multiplexed=sum(r['enabled']!=r['running'] for r in baselines.values()),
        guest=report['guest_identity'][0], timer=report['timer_lines'][0])]
    result = dict(guest=report['guest_identity'], checked_batches=len(samples), timings=timings, dispatch=dispatch_rows,
                  batch=batch_rows, hint_batch=hint_batch, mismatch=mismatch, mismatch_batch=mismatch_batch, execution=execution)
    (out/'audit.json.gz').write_bytes(gzip.compress(json.dumps(result,indent=2).encode()))
    if csv_dir:
        tables = [('samples.csv',samples), ('baselines.csv',list(baselines.values())), ('native-checks.csv',native),
                  ('inputs.csv',inputs), ('permutations.csv',permutations), ('results.csv',timings),
                  ('dispatch.csv',dispatch_rows), ('batch.csv',batch_rows), ('hint-batch.csv',hint_batch),
                  ('mismatch.csv',mismatch), ('mismatch-batch.csv',mismatch_batch), ('admission.csv',loads),
                  ('functions.csv',functions), ('native-functions.csv',report['native_functions']),
                  ('ir.csv',report['ir']), ('frontend.csv',report['frontend']), ('code.csv',report['code']), ('execution.csv',execution)]
        for name,values in tables:
            with (csv_dir/name).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(values[0]),lineterminator='\n')
                writer.writeheader(); writer.writerows(values)
            assert (csv_dir/name).stat().st_size <= 1000000
            print(name,len(values),'rows',(csv_dir/name).stat().st_size,'bytes')
        print('total CSV bytes',sum((csv_dir/n).stat().st_size for n,v in tables))
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--csv-dir',type=Path,required=True)
    args=parser.parse_args()
    extract(args.out,args.csv_dir)
