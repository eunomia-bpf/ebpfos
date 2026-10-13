#!/usr/bin/env python3
"""Check two retained CPU-local calls, joint drain and the separate KVM oracle."""
import argparse
import csv
import gzip
import json
import re
import statistics
import struct
from pathlib import Path
from extract_loaded_arrivals import raw, rows
from run_minmax import HERE, ROOT, retained_blob, retained_work_members
from racing_compare import projected_rows

STREAMS = ('cases.csv', 'sets.csv', 'state.csv', 'verdict.csv', 'effects.csv',
           'effect-verdict.csv', 'migrations.csv', 'migration-verdict.csv',
           'arrivals.csv', 'arrival-verdict.csv', 'operations.csv',
           'cpu-calls.csv', 'percpu-verdict.csv')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--regression', type=Path, required=True)
    parser.add_argument('--attempts', type=Path, nargs='*', default=[])
    parser.add_argument('--to', type=Path, default=HERE)
    parser.add_argument('--prefix', default='entry-set-concurrent')
    parser.add_argument('--baseline', type=Path, default=ROOT / 'results/rt-entry-set-percpu-20261013-04')
    parser.add_argument('--runtime-regression', type=Path)
    parser.add_argument('--response-counterexample', type=Path)
    parser.add_argument('--response-first', type=Path)
    parser.add_argument('--interrupted', type=Path)
    args = parser.parse_args()

    def write(suffix, records):
        fields = list(dict.fromkeys(k for record in records for k in record))
        path = args.to / (args.prefix + '-' + suffix + '.csv')
        with path.open('w', newline='') as output:
            writer = csv.DictWriter(output, fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert path.stat().st_size <= 1000000, path

    results, verifier, programs, context, timings, measurements, trace = [], [], [], [], [], [], []
    runtime_states = []
    for run in (args.run, args.regression):
        configuration = json.loads(raw(run, 'context.json'))
        concurrent = configuration.get('concurrent', False)
        runtime = configuration['runtime_handover']
        racing = configuration.get('racing_arrivals', False)
        count = 168 if racing else (160 if concurrent else 152)
        streams = STREAMS + (('concurrent.csv', 'concurrent-verdict.csv') if concurrent else ())
        if racing:
            streams += ('offer-verdict.csv',)
        if runtime:
            streams += ('runtime.csv', 'runtime-verdict.csv', 'handover.csv')
        for name in streams:
            native_text, compiled_text = raw(run / 'native', name), raw(run / 'compiled', name)
            if racing and name in ('arrivals.csv', 'operations.csv'):
                assert projected_rows(name, native_text) == projected_rows(name, compiled_text), (run, name)
            else:
                assert native_text == compiled_text, (run, name)
        context.extend(dict(run=run.name, field=k, value=json.dumps(v, sort_keys=True))
                       for k, v in configuration.items())
        for mode in ('native', 'compiled'):
            directory = run / mode
            assert raw(directory, 'control.rc').strip() == raw(directory, 'workload.rc').strip() == '0'
            for name in ('verdict.csv', 'migration-verdict.csv', 'arrival-verdict.csv', 'percpu-verdict.csv'):
                record = rows(directory, name)[0]
                assert record['failures'] == '0'
                results.append(dict(run=run.name, mode=mode, stream=name, **record))
            verdict = rows(directory, 'verdict.csv')[0]
            assert [int(verdict[k]) for k in ('loaded_entries', 'closed_entries', 'rejected_second_entries',
                                             'publications', 'source_calls', 'outer_calls')] == [26, 26, 8, 9, count * 2, count]
            arrival = rows(directory, 'arrival-verdict.csv')[0]
            assert int(arrival['accepted']) == int(arrival['completed']) == count
            effect = rows(directory, 'effect-verdict.csv')[0]
            assert [int(effect[k]) for k in ('partial_rollbacks', 'inverse_refusals', 'removed_journals',
                                           'repeated_removals', 'target_checks', 'residual_targets')] == [8, 1, 9, 9, 137, 0]
            results.append(dict(run=run.name, mode=mode, stream='effect-verdict.csv', **effect))
            if concurrent:
                record = rows(directory, 'concurrent-verdict.csv')[0]
                assert [int(record[k]) for k in ('joint_drains', 'remaining_call_refusals', 'accepted',
                                                'completed', 'source_calls', 'failures')] == [8, 24, count, count, count * 2, 0]
                results.append(dict(run=run.name, mode=mode, stream='concurrent-verdict.csv', **record))
            if racing:
                record = rows(directory, 'offer-verdict.csv')[0]
                assert [int(record[k]) for k in ('pairs', 'blocked_offers', 'accepted', 'completed', 'source_calls', 'failures')] == [8, 16, 168, 168, 336, 0]
                results.append(dict(run=run.name, mode=mode, stream='offer-verdict.csv', **record))
            programs.extend(dict(run=run.name, mode=mode, **r) for r in rows(directory, 'programs.csv'))
            for path in sorted(directory.glob('entry-*.log.gz')):
                log = gzip.decompress(path.read_bytes()).decode()
                processed = re.search(r'processed (\d+) insns \(limit (\d+)\)', log)
                rejected = '-rejected.' in path.name
                if rejected:
                    reason = "number of funcs in func_info doesn't match number of subprogs"
                    assert reason in log
                else:
                    reason = 'original source body checked'
                    assert processed and "pcpu_block_update') is safe for any args" in log
                if processed:
                    assert processed[2] == '1000000'
                verifier.append(dict(run=run.name, mode=mode, object=path.name,
                                     verdict='rejected' if rejected else 'admitted',
                                     processed=processed[1] if processed else '', limit=processed[2] if processed else '',
                                     reason=reason, raw_log=str(path)))
            assert len(list(directory.glob('entry-*-loaded-*.log.gz'))) == 26
            assert len(list(directory.glob('entry-*-rejected.log.gz'))) == 8
            if mode == 'compiled':
                log = raw(directory, 'runtime-owner-verifier.log' if runtime else 'manager-verifier.log')
                processed = re.search(r'processed (\d+) insns \(limit (\d+)\)', log)
                assert processed and processed[2] == '1000000'
                if not runtime:
                    assert rows(directory, 'manager-admission.csv')[0]['error'] == '0'
                verifier.append(dict(run=run.name, mode=mode, object='independent owner' if runtime else 'manager', verdict='admitted',
                                     processed=processed[1], limit=processed[2],
                                     raw_log=str(directory / ('runtime-owner-verifier.log.gz' if runtime else 'manager-verifier.log.gz'))))
            if runtime:
                record = rows(directory, 'runtime-verdict.csv')[0]
                assert [int(record[k]) for k in ('loads', 'closes', 'publications', 'held_calls',
                                                'saved_calls', 'refusals', 'failures')] == [9, 9, 9, 4, 4, 68, 0]
                results.append(dict(run=run.name, mode=mode, stream='runtime-verdict.csv', **record))
                programs.extend(dict(run=run.name, mode=mode, component='runtime', **r) for r in rows(directory, 'runtime-programs.csv'))
                logs = sorted(directory.glob('runtime-[0-9]*.log.gz'))
                assert len(logs) == 9
                for path in logs:
                    log = gzip.decompress(path.read_bytes()).decode()
                    processed = re.search(r'processed (\d+) insns \(limit (\d+)\)', log)
                    assert processed and processed[2] == '1000000'
                    verifier.append(dict(run=run.name, mode=mode, object=path.name, verdict='admitted',
                                         processed=processed[1], limit=processed[2], raw_log=str(path)))
            for name in ('timings.csv', 'copy-timings.csv') + (('runtime-timings.csv',) if runtime else ()):
                records = rows(directory, name)
                for field in records[0]:
                    if field == 'trial':
                        continue
                    values = [int(r[field]) for r in records if int(r[field])]
                    timings.extend(dict(run=run.name, mode=mode, stream=name, measure=field, ordinal=i,
                                        nanoseconds=value) for i, value in enumerate(values))
                    measurements.append(dict(run=run.name, mode=mode, stream=name, measure=field,
                                             samples=len(values), minimum=min(values), median=statistics.median(values),
                                             maximum=max(values), unit='ns'))
            log = raw(directory, 'workload.trace')
            target = raw(directory, 'trace-target').strip()
            assert target in ('pcpu_block_update', 'pcpu_alloc_noprof') and 'LOST' not in log
            total_calls = len(re.findall(r': ' + target + r'\b', log))
            busybox_calls = len(re.findall(r'^\s*[^\n]*busybox[^\n]*: ' + target + r'\b', log, re.M))
            assert total_calls > 0 and busybox_calls > 0
            trace.append(dict(run=run.name, mode=mode, target=target,
                              calls=total_calls, busybox_calls=busybox_calls))

    regression = []
    previous = args.baseline
    regression_configuration = json.loads(raw(args.regression, 'context.json'))
    regression_streams = STREAMS + (('concurrent.csv', 'concurrent-verdict.csv') if regression_configuration.get('concurrent', False) else ())
    if regression_configuration['runtime_handover']:
        regression_streams += ('runtime.csv', 'runtime-verdict.csv', 'handover.csv')
    for mode in ('native', 'compiled'):
        for name in regression_streams:
            assert raw(args.regression / mode, name) == raw(previous / mode, name), (mode, name)
            regression.append(dict(run=args.regression.name, baseline=previous.name, mode=mode, stream=name,
                                   complete_stream_equal=True))
    if args.runtime_regression:
        previous = ROOT / 'results/rt-entry-set-runtime-20261013-03'
        streams = STREAMS[:-2] + ('runtime.csv', 'runtime-verdict.csv')
        for mode in ('native', 'compiled'):
            directory = args.runtime_regression / mode
            assert raw(directory, 'control.rc').strip() == raw(directory, 'workload.rc').strip() == '0'
            for name in streams:
                assert raw(directory, name) == raw(previous / mode, name), (mode, name)
                regression.append(dict(run=args.runtime_regression.name, baseline=previous.name,
                                       mode=mode, stream=name, complete_stream_equal=True))
            record = rows(directory, 'runtime-verdict.csv')[0]
            assert [int(record[k]) for k in ('loads', 'closes', 'publications', 'held_calls',
                                            'saved_calls', 'refusals', 'failures')] == [9, 9, 9, 4, 4, 64, 0]
            results.append(dict(run=args.runtime_regression.name, mode=mode, stream='runtime-verdict.csv', **record))

    frames = rows(args.run / 'compiled', 'concurrent.csv')
    assert len(frames) == 32
    for trial in range(8):
        observations = {r['event']: r for r in frames if int(r['trial']) == trial}
        both = observations['both_source_pointers_retained']
        closed = observations['closed_with_two_calls_and_waiting_input']
        one = observations['first_finished_second_still_retained']
        drained = observations['both_finished_complete_drain']
        assert both['holder1'] == both['holder2'] == '1' and both['closed'] == '0'
        assert both['slot1'] == both['slot2'] == both['binding']
        assert closed['closed'] == '1' and closed['arrival0'] == '1'
        assert closed['first_returned'] == closed['second_returned'] == '0'
        assert one['holder1'] == '0' and one['holder2'] == '1' and one['slot2'] == one['binding']
        assert one['first_returned'] == '1' and one['second_returned'] == '0'
        assert one['scan_finished'] == '1' and one['scan_error'] == '0' and one['closed'] == '1'
        # A complete scan with a blocker returns EBUSY without a validation error.
        assert drained['holder0'] == drained['holder1'] == drained['holder2'] == '0'
        assert drained['scan_finished'] == '1' and drained['scan_error'] == '0'
        assert drained['arrival0'] == '1' and drained['arrival1'] == drained['arrival2'] == '3'
        assert len({r['binding'] for r in observations.values()}) == 1
        for r in observations.values():
            assert len(bytes.fromhex(r['complete_slots'])) == 72
            assert len(bytes.fromhex(r['complete_arrivals'])) == 144
        # Input zero is accepted only after the initial two-holder observation.
        assert bytes.fromhex(closed['complete_arrivals'])[:48] == bytes.fromhex(one['complete_arrivals'])[:48] == bytes.fromhex(drained['complete_arrivals'])[:48]

    operations = rows(args.run / 'compiled', 'operations.csv')
    calls = rows(args.run / 'compiled', 'cpu-calls.csv')
    racing = json.loads(raw(args.run, 'context.json')).get('racing_arrivals', False)
    count = 168 if racing else 160
    assert len(operations) == len(calls) == len({r['operation'] for r in operations}) == count
    assert [int(r['source_calls']) for r in operations] == list(range(2, count * 2 + 1, 2))
    for operation, call in zip(operations, calls):
        cpu = int(operation['operation']) >> 32
        sequence = int(operation['operation']) & 0xffffffff
        width = 32 if call['variant'] == '1' else 40
        assert int(call['expected_cpu']) == int(call['actual_cpu']) == cpu
        assert call['variant'] == operation['variant'] and call['entry'] == operation['entry']
        before, after = bytes.fromhex(call['complete_before']), bytes.fromhex(call['complete_after'])
        assert len(before) == len(after) == width * 4
        assert after[cpu * width + (8 if width == 40 else 0):(cpu + 1) * width] == bytes.fromhex(operation['complete_returned_value'])
        held = 3000 <= sequence < 3008 or (1000 <= sequence < 1024 and (sequence - 1000) % 3 == 0)
        if not held:
            assert call['other_cpus_unchanged'] == '1'
            assert all(before[i * width:(i + 1) * width] == after[i * width:(i + 1) * width] for i in range(4) if i != cpu)
    for trial in range(8):
        held = [r for r in operations if int(r['trial']) == trial and int(r['operation']) & 0xffffffff in (1000 + trial * 3, 3000 + trial)]
        assert len(held) == 2 and len({int(r['operation']) >> 32 for r in held}) == 2
        assert len({r['entry'] for r in held}) == 2 and len({r['variant'] for r in held}) == 1

    arrivals = rows(args.run / 'compiled', 'arrivals.csv')
    for r in arrivals:
        assert r['operation'] == r['expected_operation'] and r['first'] == r['expected_first'] and r['second'] == r['expected_second']
        value = bytes.fromhex(r['complete_record'])
        assert len(value) == 48
        assert struct.unpack('<QQQQQI', value[:44]) == tuple(int(r[k]) for k in ('first', 'second', 'operation', 'acceptance', 'claimant', 'state'))
    states = rows(args.run / 'compiled', 'state.csv')
    for trial in range(8):
        values = {r['event']: r['complete_owned_storage'] for r in states if int(r['trial']) == trial}
        assert values['held_before_preparation'] == values['failed_candidate_preserves_state']
        assert values['drained_state'] == values['cancel_preserves_post_drain_state'] == values['partial_publication_preserves_state']
    migrations = rows(args.run / 'compiled', 'migrations.csv')
    assert len(migrations) == 44
    for r in migrations:
        assert len(bytes.fromhex(r['old_storage'])) == 128 and len(bytes.fromhex(r['new_storage'])) == 160
        if r['event'] == 'copied_for_publication':
            assert r['expected'] == r['completed'] == '4' and r['phase'] == '1'
            old, new = bytes.fromhex(r['old_storage']), bytes.fromhex(r['new_storage'])
            for cpu in range(4):
                assert new[cpu * 40:cpu * 40 + 8] == bytes(8)
                assert old[cpu * 32:(cpu + 1) * 32] == new[cpu * 40 + 8:(cpu + 1) * 40]
        if r['event'] == 'published_complete_layout_set':
            assert r['phase'] == '3' and r['binding'] == r['selected'] and r['closed'] == '0'
    provider = ROOT / 'results/rt-busybox-pcpu-20261012-03'
    restored = retained_work_members(args.run, ('v1.o', 'v2.o'))
    metadata = []
    for name in ('v1.o', 'v2.o'):
        assert restored[name] == gzip.decompress(retained_blob(provider, name + '.gz'))
        metadata.append(dict(object=name, byte_identical=True, baseline=provider.name))
    if racing or json.loads(raw(args.run, 'context.json'))['runtime_handover']:
        previous = ROOT / 'results/rt-entry-set-concurrent-20261013-04'
        for name in ('component1.o.gz', 'component2.o.gz'):
            assert gzip.decompress((args.run / name).read_bytes()) == gzip.decompress((previous / name).read_bytes())
            metadata.append(dict(object=name, byte_identical=True, baseline=previous.name))
    if json.loads(raw(args.run, 'context.json'))['runtime_handover']:
        handover = rows(args.run / 'compiled', 'handover.csv')
        assert len(handover) == 24
        for trial in range(8):
            observations = {r['event']: r for r in handover if int(r['trial']) == trial}
            if not trial % 2:
                before = observations['prepared_runtime_with_retained_source_pointers']
                after = observations['new_runtime_with_retained_source_pointers']
                assert before['holder1'] == before['holder2'] == after['holder1'] == after['holder2'] == '1'
                assert before['source_binding'] == after['source_binding'] and after['source_closed'] == '0'
            else:
                first = observations['saved_runtime_after_one_cpu_copy']
                copied = observations['saved_runtime_after_four_cpu_copies']
                before = observations['source_layout_published_old_runtime_quiescent']
                after = observations['new_runtime_after_successful_layout_publication']
                assert first['completed'] == '1' and copied['completed'] == '4'
                assert first['runtime_holder'] == copied['runtime_holder'] == '2'
                assert first['phase'] == copied['phase'] == '1'
                assert first['runtime_closed'] == copied['runtime_closed'] == before['runtime_closed'] == '1'
                assert first['source_closed'] == copied['source_closed'] == '1'
                assert before['runtime_holder'] == '0' and before['source_closed'] == '0' and before['phase'] == '3'
                assert after['phase'] == '3' and after['completed'] == after['expected'] == '4'
                assert copied['complete_arrivals'] == before['complete_arrivals'] == after['complete_arrivals']
            assert before['old_storage'] == after['old_storage'] and before['new_storage'] == after['new_storage']
            assert before['transaction_storage'] == after['transaction_storage']
            assert before['complete_arrivals'] == after['complete_arrivals']
            assert before['runtime_binding'] != after['runtime_binding'] and before['runtime_variant'] != after['runtime_variant']
            assert after['runtime_closed'] == after['runtime_holder'] == '0'
        maps = rows(args.run / 'compiled', 'handover-maps.csv')
        assert len(maps) == 24 and len({(r['old_map_id'], r['new_map_id']) for r in maps}) == 1
        assert all(r['old_map_id'] != r['new_map_id'] for r in maps)
        runtime_states = rows(args.run / 'compiled', 'runtime.csv')
        assert len(runtime_states) == 34
        assert runtime_states[-1]['binding'] == runtime_states[-1]['state0'] == runtime_states[-1]['state1'] == '0'
        for trial in range(8):
            observations = {r['event']: r for r in runtime_states if int(r['trial']) == trial}
            blocked = observations['saved_runtime_refuses' if trial % 2 else 'held_runtime_refuses']
            assert blocked['holder0'] == ('2' if trial % 2 else '1') and blocked['closed'] == '1'
            finished = observations['saved_runtime_finished' if trial % 2 else 'held_runtime_finished']
            assert finished['holder0'] == '0' and finished['closed'] == '1'
        write('handover', handover)
        write('maps', maps)
        write('runtime', runtime_states)
        contracts = []
        for variant in (1, 2):
            contracts.extend(dict(variant=variant, field=k, value=json.dumps(v, sort_keys=True))
                             for k, v in json.loads(raw(args.run, f'runtime-contract{variant}.json')).items())
        assert gzip.decompress((args.run / 'runtime-contract1.bin.gz').read_bytes()) == gzip.decompress((args.run / 'runtime-contract2.bin.gz').read_bytes())
        write('contracts', contracts)
    attempts = []
    if racing:
        offers = []
        for mode in ('native', 'compiled'):
            directory = args.run / mode
            accepted_offers = rows(directory, 'offers.csv')
            assert len(accepted_offers) == 16
            observations = rows(directory, 'arrivals.csv')
            completed = rows(directory, 'operations.csv')
            for trial in range(8):
                pair = [r for r in accepted_offers if int(r['trial']) == trial]
                tickets = [int(r['acceptance']) for r in pair]
                assert len(pair) == 2 and abs(tickets[0] - tickets[1]) == 2
                for offer in pair:
                    assert offer['first_result'] == '-11' and int(offer['attempts']) >= 2
                    assert offer['acceptance'] == offer['stored_acceptance'] and offer['state'] == '1'
                    value = bytes.fromhex(offer['complete_record'])
                    assert struct.unpack('<QQQQQI', value[:44]) == (int(offer['first']), int(offer['second']), int(offer['operation']), int(offer['acceptance']), 0, 1)
                    assert len([r for r in completed if r['operation'] == offer['operation'] and r['acceptance'] == offer['acceptance']]) == 1
                    waiting = [r for r in observations if r['operation'] == offer['operation'] and r['event'] in ('accepted', 'preserved_after_publication_rollback', 'waiting_in_published_layout', 'waiting_survives_all_old_closes')]
                    assert len(waiting) == 4 and len({r['complete_record'] for r in waiting}) == 1
            offers.extend(dict(mode=mode, **r) for r in accepted_offers)
        write('offers', offers)
        write('arrival-raw', [dict(mode=mode, **r) for mode in ('native', 'compiled') for r in rows(args.run / mode, 'arrivals.csv')])
        write('operation-raw', [dict(mode=mode, **r) for mode in ('native', 'compiled') for r in rows(args.run / mode, 'operations.csv')])
    if args.response_counterexample:
        diagnostic, dispatches = [], []
        for mode in ('native', 'compiled'):
            directory = args.response_counterexample / mode
            assert raw(directory, 'control.rc').strip() == '12' and raw(directory, 'workload.rc').strip() == '143'
            record = rows(directory, 'response-verdict.csv')[0]
            assert record['accepted'] == record['distinct_acceptances'] == '2' and int(record['lost_shared_replies']) >= 1 and record['failures'] == '0'
            pair = rows(directory, 'offers.csv')
            assert len(pair) == 2 and pair[0]['legacy_response'] == pair[1]['legacy_response']
            assert pair[0]['acceptance'] != pair[1]['acceptance']
            assert any(r['acceptance'] != r['legacy_response'] for r in pair)
            dispatched = rows(directory, 'response-dispatch.csv')
            assert len(dispatched) == 2 and int(record['stale_dispatches']) >= 1
            stale = 0
            for offer, dispatch in zip(pair, dispatched):
                assert dispatch['actual_acceptance'] == offer['acceptance']
                assert dispatch['shared_reply'] == offer['legacy_response']
                if dispatch['actual_acceptance'] != dispatch['shared_reply']:
                    assert dispatch['result'] == '-116' and dispatch['state'] == '1' and dispatch['holders'] == '0'
                    stale += 1
                else:
                    assert int(dispatch['result']) > 0 and dispatch['state'] == '2' and dispatch['holders'] == '4'
            assert stale == int(record['stale_dispatches'])
            diagnostic.extend(dict(run=args.response_counterexample.name, mode=mode, **r) for r in pair)
            dispatches.extend(dict(run=args.response_counterexample.name, mode=mode, **r) for r in dispatched)
            results.append(dict(run=args.response_counterexample.name, mode=mode, stream='response-verdict.csv', **record))
        write('response-counterexample', diagnostic)
        write('response-dispatch', dispatches)
    if args.interrupted:
        directory = args.interrupted / 'native'
        assert raw(directory, 'control.rc').strip() == raw(directory, 'workload.rc').strip() == '0'
        assert rows(directory, 'verdict.csv')[0]['source_calls'] == '336'
        assert not (args.interrupted / 'compiled/control.rc.gz').exists()
        attempts.append(dict(run=args.interrupted.name, native_completed=True, compiled_completion=False,
                             reason='compiled serial result archive is incomplete; runner no longer present; cause unobserved'))
    if args.response_first:
        for mode in ('native', 'compiled'):
            directory = args.response_first / mode
            assert raw(directory, 'control.rc').strip() == '12' and raw(directory, 'workload.rc').strip() == '143'
            record = rows(directory, 'response-verdict.csv')[0]
            assert record['accepted'] == record['distinct_acceptances'] == '2' and int(record['lost_shared_replies']) >= 1 and record['failures'] == '0'
            results.append(dict(run=args.response_first.name, mode=mode, stream='response-verdict.csv', **record))
    for run in args.attempts:
        guest = (run / 'native').exists()
        if guest:
            if run.name.startswith('rt-percpu-runtime-'):
                assert raw(run / 'native', 'control.rc').strip() == '20'
                assert raw(run / 'native', 'workload.rc').strip() == '143'
                assert not (run / 'compiled').exists()
                assert len(rows(run / 'native', 'operations.csv')) == 20
                assert len(rows(run / 'native', 'runtime.csv')) == 5
                log = raw(run / 'native', 'control.log')
                if log:
                    assert 'runtime reuse missing map rt_pcpu_old candidate=1 current=0' in log
                    reason = 'repeated reuse cannot find current map by original name; retain actual map objects before reuse'
                else:
                    reason = 'undifferentiated control exit during next runtime preparation; completed first replacement and 20 source entries'
                attempts.append(dict(run=run.name, guest_executed=True, compiled_executed=False,
                                     completed_source_entries=20, control_rc=20, reason=reason))
                continue
            assert raw(run / 'native', 'control.rc').strip() == '8'
            assert raw(run / 'native', 'workload.rc').strip() == '143'
            assert not (run / 'compiled').exists()
            log = raw(run / 'native', 'entry-99-0-loaded-0.log')
            assert 'R2 unbounded memory access' in log and 'processed 38 insns' in log
            reason = 'callback-exposed selector reloaded without range; separate callback context preserves original selector'
        elif (run / 'failure.log.gz').exists():
            assert 'misleading indentation' in raw(run, 'failure.log')
            reason = 'host indentation diagnostic; no guest'
        else:
            assert 'incomplete-edit runner was explicitly terminated' in raw(run, 'orchestration.log')
            reason = 'interrupted incomplete local edit before guest launch'
        attempts.append(dict(run=run.name, guest_executed=guest, source_executed=False, reason=reason))
    for suffix, records in (('results', results), ('verifier', verifier), ('programs', programs),
                            ('context', context), ('timings', timings), ('measurements', measurements),
                            ('trace', trace), ('regression', regression), ('metadata', metadata),
                            ('concurrent', frames), ('operations', operations), ('cpu-calls', calls),
                            ('arrivals', arrivals), ('state', states), ('migrations', migrations)):
        write(suffix, records)
    if attempts:
        write('attempts', attempts)
    for suffix in ('cases', 'sets', 'effects'):
        write(suffix, rows(args.run / 'compiled', suffix + '.csv'))
    print(json.dumps(dict(accepted=count, source_calls=count * 2, joint_drains=8, observations=len(frames),
                          arrival_observations=len(arrivals), verifier_records=len(verifier), measurements=measurements), indent=2))


if __name__ == '__main__':
    main()
