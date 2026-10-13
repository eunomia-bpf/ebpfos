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
DATA_STREAMS = ('cases.csv', 'state.csv', 'verdict.csv', 'cpu-calls.csv',
                'arrival-verdict.csv', 'effect-verdict.csv', 'migration-verdict.csv',
                'percpu-verdict.csv', 'concurrent-verdict.csv')


def executable_sections(blob):
    """Report actual ELF code and its relocations without directory debug data."""
    assert blob[:6] == b'\x7fELF\x02\x01'
    offset = struct.unpack_from('<Q', blob, 40)[0]
    stride, count, names_index = struct.unpack_from('<HHH', blob, 58)
    headers = [struct.unpack_from('<IIQQQQIIQQ', blob, offset + i * stride) for i in range(count)]
    names_header = headers[names_index]
    names = blob[names_header[4]:names_header[4] + names_header[5]]
    selected = {i for i, header in enumerate(headers) if header[2] & 4}
    result = {}
    for index, header in enumerate(headers):
        if index in selected or (header[1] in (4, 9) and header[7] in selected):
            name = names[header[0]:].split(b'\0', 1)[0].decode()
            result[name] = blob[header[4]:header[4] + header[5]]
    assert result
    return result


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
    parser.add_argument('--state-baseline', type=Path)
    parser.add_argument('--slot-counterexample', type=Path)
    parser.add_argument('--completion-counterexample', type=Path)
    parser.add_argument('--defer-counterexample', type=Path)
    parser.add_argument('--abort-counterexample', type=Path)
    parser.add_argument('--copy-counterexample', type=Path)
    parser.add_argument('--retention-counterexample', type=Path)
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
        claims = configuration.get('racing_claims', False)
        count = 168 if racing else (160 if concurrent else 152)
        streams = STREAMS + (('concurrent.csv', 'concurrent-verdict.csv') if concurrent else ())
        if racing:
            streams += ('offer-verdict.csv',)
        if claims:
            streams += ('claim-states.csv', 'claim-verdict.csv')
        if configuration.get('slot_tokens'):
            streams += ('slot-tokens.csv', 'slot-verdict.csv')
        if configuration.get('bound_completion'):
            streams += ('completion-verdict.csv',)
        if configuration.get('defer_checks'):
            streams += ('defer-verdict.csv', 'defer-states.csv')
        if configuration.get('defer_closed'):
            streams += ('defer-closed.csv',)
        if configuration.get('pending_handoff'):
            streams += ('pending-handoff.csv', 'pending-handoff-verdict.csv')
        if configuration.get('abort_ownership'):
            streams += ('abort-commands.csv','abort-verdict.csv')
        if configuration.get('copy_ownership'):
            streams += ('copy-commands.csv','copy-verdict.csv')
        if configuration.get('retention_ownership'):
            streams += ('retention-commands.csv','retention-verdict.csv')
        if runtime:
            streams += ('runtime.csv', 'runtime-verdict.csv', 'handover.csv')
        for name in streams:
            native_text, compiled_text = raw(run / 'native', name), raw(run / 'compiled', name)
            if racing and name in ('arrivals.csv', 'operations.csv', 'defer-states.csv','retention-commands.csv'):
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
            if claims:
                record = rows(directory, 'claim-verdict.csv')[0]
                assert [int(record[k]) for k in ('pairs', 'winners', 'busy', 'accepted', 'completed', 'source_calls', 'failures')] == [8, 8, 8, 168, 168, 336, 0]
                results.append(dict(run=run.name, mode=mode, stream='claim-verdict.csv', **record))
            if configuration.get('slot_tokens'):
                record = rows(directory, 'slot-verdict.csv')[0]
                assert [int(record[k]) for k in ('pairs', 'refusals', 'accepted', 'completed', 'source_calls', 'failures')] == [8, 16, count, count, count * 2, 0]
                results.append(dict(run=run.name, mode=mode, stream='slot-verdict.csv', **record))
            if configuration.get('bound_completion'):
                record = rows(directory, 'completion-verdict.csv')[0]
                assert [int(record[k]) for k in ('completed', 'wrong_pair_refusals', 'pending_refusals', 'raced_pairs', 'source_calls', 'failures')] == [count, 8 if configuration.get('completion_checks') else 0, count + (8 if configuration.get('defer_checks') else 0) + (8 if configuration.get('pending_handoff') else 0), 8 if configuration.get('racing_completions') else 0, count*2, 0]
                results.append(dict(run=run.name, mode=mode, stream='completion-verdict.csv', **record))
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
    if regression_configuration.get('inventory_tickets'):
        # Opaque execution tickets changed. Compare Linux state and multiplicity;
        # each guest's full ticket/holder histories remain independently checked.
        regression_streams = DATA_STREAMS + ('runtime-verdict.csv', 'handover.csv')
    if regression_configuration.get('bound_completion'):
        regression_streams = DATA_STREAMS + ('runtime-verdict.csv',)
    if regression_configuration.get('defer_checks'):
        regression_streams = tuple(name for name in regression_streams if name != 'arrival-verdict.csv')
    for mode in ('native', 'compiled'):
        for name in regression_streams:
            assert raw(args.regression / mode, name) == raw(previous / mode, name), (mode, name)
            regression.append(dict(run=args.regression.name, baseline=previous.name, mode=mode, stream=name,
                                   complete_stream_equal=True))
    if args.state_baseline:
        configuration = json.loads(raw(args.run, 'context.json'))
        assert configuration.get('racing_claims') and configuration.get('racing_arrivals')
        for mode in ('native', 'compiled'):
            baseline_streams = DATA_STREAMS + ('offer-verdict.csv',) if configuration.get('slot_tokens') else STREAMS + ('concurrent.csv', 'concurrent-verdict.csv', 'offer-verdict.csv')
            if configuration.get('defer_checks'):
                baseline_streams = tuple(name for name in baseline_streams if name != 'arrival-verdict.csv')
            for name in baseline_streams:
                current_text = raw(args.run / mode, name)
                previous_text = raw(args.state_baseline / mode, name)
                projected = name in ('arrivals.csv', 'operations.csv')
                if projected:
                    assert projected_rows(name, current_text) == projected_rows(name, previous_text), (mode, name)
                else:
                    assert current_text == previous_text, (mode, name)
                regression.append(dict(run=args.run.name, baseline=args.state_baseline.name, mode=mode, stream=name,
                                       complete_stream_equal=not projected, opaque_acceptance_projection=projected))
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
        assert closed['closed'] == '1' and closed['arrival0'] == ('2' if json.loads(raw(args.run, 'context.json')).get('pending_handoff') else '1')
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
        assert bytes.fromhex(closed['complete_arrivals'])[:48] == bytes.fromhex(one['complete_arrivals'])[:48]
        if not json.loads(raw(args.run, 'context.json')).get('pending_handoff'):
            assert bytes.fromhex(one['complete_arrivals'])[:48] == bytes.fromhex(drained['complete_arrivals'])[:48]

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
    if args.state_baseline:
        name = 'manager.o.gz'
        current = gzip.decompress((args.run / name).read_bytes())
        previous = gzip.decompress((args.state_baseline / name).read_bytes())
        same_code = executable_sections(current) == executable_sections(previous)
        if not json.loads(raw(args.run, 'context.json')).get('slot_tokens') or (json.loads(raw(args.run, 'context.json')).get('pending_handoff') and not json.loads(raw(args.run, 'context.json')).get('abort_ownership')):
            assert same_code
        metadata.append(dict(object=name, byte_identical=current == previous,
                             executable_sections_and_relocations_equal=same_code,
                             difference=('registration retention under command ownership' if json.loads(raw(args.run, 'context.json')).get('retention_ownership') else 'generated copy ownership' if json.loads(raw(args.run, 'context.json')).get('copy_ownership') else 'migration command phase ownership' if json.loads(raw(args.run, 'context.json')).get('abort_ownership') else 'return pending input to waiting' if json.loads(raw(args.run, 'context.json')).get('defer_checks') else 'bound input/execution completion' if json.loads(raw(args.run, 'context.json')).get('bound_completion') else 'inventory-wide execution tickets') if not same_code else 'generated migration debug source directory', baseline=args.state_baseline.name))
        for name in ('component1.o.gz', 'component2.o.gz'):
            assert gzip.decompress((args.run / name).read_bytes()) == gzip.decompress((args.state_baseline / name).read_bytes())
            metadata.append(dict(object=name, byte_identical=True, baseline=args.state_baseline.name))
    if racing or json.loads(raw(args.run, 'context.json'))['runtime_handover']:
        previous = ROOT / 'results/rt-entry-set-concurrent-20261013-04'
        for name in ('component1.o.gz', 'component2.o.gz'):
            assert gzip.decompress((args.run / name).read_bytes()) == gzip.decompress((previous / name).read_bytes())
            metadata.append(dict(object=name, byte_identical=True, baseline=previous.name))
    if regression_configuration.get('pending_handoff') and not regression_configuration.get('abort_ownership'):
        for name in ('manager1.o.gz','manager2.o.gz','runtime-owner.o.gz'):
            current=gzip.decompress((args.regression/name).read_bytes())
            previous=gzip.decompress((args.baseline/name).read_bytes())
            assert executable_sections(current)==executable_sections(previous)
            metadata.append(dict(object=name,byte_identical=current==previous,executable_sections_and_relocations_equal=True,baseline=args.baseline.name))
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
    completion_rows, completion_pairs, completion_attempts = [], [], []
    for run in (args.run, args.regression):
        configuration = json.loads(raw(run, 'context.json'))
        if not configuration.get('bound_completion'):
            continue
        completion_count = 168 if configuration.get('racing_arrivals') else 160
        for mode in ('native', 'compiled'):
            directory = run / mode
            states = rows(directory, 'completion-states.csv')
            assert len(states) == completion_count
            operations_done = rows(directory, 'operations.csv')
            for state in states:
                token = int(state['claimant'])
                before, after = bytes.fromhex(state['record_before']), bytes.fromhex(state['record_after'])
                old = struct.unpack('<QQQQQII', before);new = struct.unpack('<QQQQQII', after)
                actual_operation=next(r for r in operations_done if r['operation']==str(old[2]))
                assert int(actual_operation['acceptance'])==old[3] and int(actual_operation['claimant'])==old[4]
                assert old[2] == int(state['operation']) and old[4:6] == (token, 2)
                assert new == old[:5] + (3, old[6])
                slot_before = struct.unpack('<QIIQ', bytes.fromhex(state['slot_before']))
                slot_after = struct.unpack('<QIIQ', bytes.fromhex(state['slot_after']))
                assert slot_before[0] > 0 and slot_before[1:3] == (1, 2) and slot_before[3] == token
                assert slot_after == (0, 0, slot_before[2], token)
                assert len([r for r in operations_done if r['operation'] == state['operation'] and r['claimant'] == state['claimant']]) == 1
            pairs = rows(directory, 'completion-pairs.csv')
            assert len(pairs) == (8 if configuration.get('completion_checks') else 0)
            for pair in pairs:
                assert pair['result'] == '-116' and pair['first_returned'] == '1' and pair['second_returned'] == '0'
                assert all(pair[k+'_before'] == pair[k+'_after'] for k in ('input','slot','peer'))
                assert struct.unpack('<QQQQQII', bytes.fromhex(pair['input_before']))[5] == 2
                assert struct.unpack('<QIIQ', bytes.fromhex(pair['slot_before']))[1] == struct.unpack('<QIIQ', bytes.fromhex(pair['peer_before']))[1] == 1
            if configuration.get('racing_completions'):
                calls = rows(directory, 'completion-attempts.csv');assert len(calls) == 16
                for trial in range(8):
                    group = [r for r in calls if int(r['trial']) == trial]
                    assert len(group) == 2 and {r['actor'] for r in group} == {'0','1'}
                    assert sorted(int(r['result']) for r in group) == [-114,0]
                    raced = [r for r in states if int(r['trial']) == trial and r['raced'] == '1']
                    assert len(raced) == 1 and all(r['claimant'] == raced[0]['claimant'] and int(r['attempts']) >= 1 for r in group)
                completion_attempts.extend(dict(run=run.name,mode=mode,**r) for r in calls)
            completion_rows.extend(dict(run=run.name,mode=mode,**r) for r in states)
            completion_pairs.extend(dict(run=run.name,mode=mode,**r) for r in pairs)
    if completion_rows:
        write('completion-states',completion_rows);write('completion-pairs',completion_pairs)
    if completion_attempts:
        write('completion-attempts',completion_attempts)
    deferred_rows, deferred_attempts, deferred_closed = [], [], []
    for run in (args.run,args.regression):
        configuration=json.loads(raw(run,'context.json'))
        if not configuration.get('defer_checks'):continue
        deferred_count=168 if configuration.get('racing_arrivals') else 160
        for mode in ('native','compiled'):
            directory=run/mode;verdict=rows(directory,'defer-verdict.csv')[0]
            assert [int(verdict[k]) for k in ('deferred','raced_pairs','executing_refusals','completed_refusals','stale_entries','source_calls','failures')] == [8,8 if configuration.get('racing_deferrals') else 0,deferred_count,deferred_count,8,deferred_count*2,0]
            results.append(dict(run=run.name,mode=mode,stream='defer-verdict.csv',**verdict))
            states_deferred=rows(directory,'defer-states.csv')
            assert len(states_deferred)==32+2*deferred_count
            for state in states_deferred:
                before=struct.unpack('<QQQQQII',bytes.fromhex(state['record_before']))
                after=struct.unpack('<QQQQQII',bytes.fromhex(state['record_after']))
                slot_before=struct.unpack('<QIIQ',bytes.fromhex(state['slot_before']))
                slot_after=struct.unpack('<QIIQ',bytes.fromhex(state['slot_after']))
                assert state['source_calls_before']==state['source_calls_after']
                token=int(state['claimant']);event=state['event']
                completed_operation=next(r for r in rows(directory,'operations.csv') if r['operation']==str(before[2]))
                assert int(completed_operation['acceptance'])==before[3]
                if configuration.get('racing_arrivals'):
                    offers_matching=[r for r in rows(directory,'offers.csv') if r['operation']==str(before[2])]
                    if offers_matching:
                        assert len(offers_matching)==1 and int(offers_matching[0]['acceptance'])==int(offers_matching[0]['stored_acceptance'])==before[3]
                if event=='pending':
                    assert state['result']=='0' and before[4:6]==(token,2) and slot_before[0]>0 and slot_before[1:3]==(4,2) and slot_before[3]==token
                    assert after==before[:4]+(0,1,before[6]) and slot_after==(0,0,slot_before[2],token)
                    later=[r for r in rows(directory,'operations.csv') if r['operation']==str(before[2])]
                    assert len(later)==1 and int(later[0]['claimant'])>token and int(later[0]['acceptance'])==before[3]
                else:
                    assert after==before and slot_after==slot_before
                    assert int(state['result'])==(-16 if event=='executing' else -116)
                    if event=='executing':assert before[5]==2 and slot_before[1]==1
                    elif event=='completed':assert before[5]==3 and slot_before[0]==slot_before[1]==0
                    elif event=='duplicate_defer':assert before[4:6]==(0,1) and slot_before[0]==slot_before[1]==0
                    elif event=='reclaimed_old_owner':assert before[4]>token and slot_before[3]==before[4] and slot_before[1]==4
                    else:assert event=='wrong_claimant' and token!=before[4]
            if configuration.get('racing_deferrals'):
                calls_deferred=rows(directory,'defer-attempts.csv');assert len(calls_deferred)==16
                for trial in range(8):
                    group=[r for r in calls_deferred if int(r['trial'])==trial]
                    state=next(r for r in states_deferred if int(r['trial'])==trial and r['event']=='pending')
                    assert len(group)==2 and {r['actor'] for r in group}=={'0','1'} and sorted(int(r['result']) for r in group)==[-116,0]
                    assert all(r['claimant']==state['claimant'] and int(r['attempts'])>=1 for r in group)
                deferred_attempts.extend(dict(run=run.name,mode=mode,**r) for r in calls_deferred)
            if configuration.get('defer_closed'):
                closed_records=rows(directory,'defer-closed.csv');assert len(closed_records)==8
                for record in closed_records:
                    assert [int(record[k]) for k in ('closed_before','closed_after','scan_before','scan_after','begin_closed')]==[1,1,-16,0,-11]
                    state=next(r for r in states_deferred if r['trial']==record['trial'] and r['event']=='pending')
                    assert record['record_after']==record['record_reopened']==state['record_after']
                deferred_closed.extend(dict(run=run.name,mode=mode,**r) for r in closed_records)
            deferred_rows.extend(dict(run=run.name,mode=mode,**r) for r in states_deferred)
    if deferred_rows:write('defer-states',deferred_rows)
    if deferred_attempts:write('defer-attempts',deferred_attempts)
    if deferred_closed:write('defer-closed',deferred_closed)
    handoff_rows = []
    for run in (args.run,args.regression):
        configuration=json.loads(raw(run,'context.json'))
        if not configuration.get('pending_handoff'):continue
        handoff_count=168 if configuration.get('racing_arrivals') else 160
        for mode in ('native','compiled'):
            directory=run/mode;verdict=rows(directory,'pending-handoff-verdict.csv')[0]
            assert [int(verdict[k]) for k in ('handoffs','pending_only_refusals','stale_refusals','accepted','completed','source_calls','failures')]==[8,24,32,handoff_count,handoff_count,handoff_count*2,0]
            results.append(dict(run=run.name,mode=mode,stream='pending-handoff-verdict.csv',**verdict))
            states_handoff=rows(directory,'pending-handoff.csv');assert len(states_handoff)==80
            for trial in range(8):
                group={r['event']:r for r in states_handoff if int(r['trial'])==trial}
                assert set(group)=={'reserved_old_entry','closed_old_entry','only_pending_blocks','returned_to_waiting','copy_cancelled','publication_rolled_back','new_layout_published','reclaimed_new_entry','old_set_closed','completed_new_entry'}
                parse=lambda event:struct.unpack('<QQQQQII',bytes.fromhex(group[event]['record']))
                slot=lambda event:struct.unpack('<QIIQ',bytes.fromhex(group[event]['slot']))
                old_token=int(group['reserved_old_entry']['old_claimant']);old_version=int(group['reserved_old_entry']['old_version'])
                old_record=parse('reserved_old_entry');old_slot=slot('reserved_old_entry')
                assert old_record[4:6]==(old_token,2) and old_slot==(old_version,4,2,old_token)
                assert group['reserved_old_entry']['closed']=='0'
                for event in ('closed_old_entry','only_pending_blocks'):
                    assert parse(event)==old_record and slot(event)==old_slot and group[event]['binding']==str(old_version) and group[event]['closed']=='1'
                assert group['closed_old_entry']['scan_blockers']=='3' and group['only_pending_blocks']['scan_blockers']=='1'
                waiting=old_record[:4]+(0,1,old_record[6]);free_slot=(0,0,2,old_token)
                for event in ('returned_to_waiting','copy_cancelled','publication_rolled_back','new_layout_published'):
                    assert parse(event)==waiting and slot(event)==free_slot
                for event in ('returned_to_waiting','copy_cancelled','publication_rolled_back'):
                    assert group[event]['binding']==str(old_version) and group[event]['closed']=='1'
                    active_storage='old_storage' if not trial%2 else 'new_storage'
                    assert group[event][active_storage]==group['only_pending_blocks'][active_storage]
                assert group['returned_to_waiting']['scan_blockers']=='0'
                assert group['returned_to_waiting']['old_storage']==group['only_pending_blocks']['old_storage'] and group['returned_to_waiting']['new_storage']==group['only_pending_blocks']['new_storage']
                all_before=bytes.fromhex(group['only_pending_blocks']['all_slots']);all_after=bytes.fromhex(group['returned_to_waiting']['all_slots'])
                assert len(all_before)==len(all_after)==72 and all_before[24:]==all_after[24:]
                assert all(struct.unpack('<QIIQ',all_before[i*24:(i+1)*24])[1]==0 for i in (1,2))
                new_version=int(group['new_layout_published']['binding']);assert new_version!=old_version
                assert group['new_layout_published']['closed']=='0' and group['new_layout_published']['phase']=='3'
                for event in ('reclaimed_new_entry','old_set_closed'):
                    assert group[event]['binding']==str(new_version) and group[event]['closed']=='0'
                    assert group[event]['old_storage']==group['new_layout_published']['old_storage'] and group[event]['new_storage']==group['new_layout_published']['new_storage']
                fresh=parse('reclaimed_new_entry');new_slot=slot('reclaimed_new_entry')
                assert fresh[:4]==waiting[:4] and fresh[4]>old_token and fresh[5:]==(2,old_record[6])
                assert new_slot==(new_version,4,2,fresh[4]) and parse('old_set_closed')==fresh and slot('old_set_closed')==new_slot
                assert parse('completed_new_entry')==fresh[:5]+(3,fresh[6]) and slot('completed_new_entry')==(0,0,2,fresh[4])
                complete=[r for r in rows(directory,'operations.csv') if int(r['operation'])==old_record[2]]
                assert len(complete)==1 and int(complete[0]['claimant'])==fresh[4] and int(complete[0]['acceptance'])==old_record[3] and int(complete[0]['variant'])==2-trial%2
                assert int(group['only_pending_blocks']['source_calls'])==int(group['reserved_old_entry']['source_calls'])+4
                assert all(group[e]['source_calls']==group['only_pending_blocks']['source_calls'] for e in ('returned_to_waiting','copy_cancelled','publication_rolled_back','new_layout_published','reclaimed_new_entry','old_set_closed'))
                assert int(group['completed_new_entry']['source_calls'])==int(group['old_set_closed']['source_calls'])+2
            handoff_rows.extend(dict(run=run.name,mode=mode,**r) for r in states_handoff)
    if handoff_rows:write('pending-handoff',handoff_rows)
    abort_rows = []
    for run in (args.run,args.regression):
        configuration=json.loads(raw(run,'context.json'))
        if not configuration.get('abort_ownership'):continue
        abort_count=168 if configuration.get('racing_arrivals') else 160
        for mode in ('native','compiled'):
            directory=run/mode;verdict=rows(directory,'abort-verdict.csv')[0]
            assert [int(verdict[k]) for k in ('trials','abort_refusals','publish_refusals','restart_refusals','source_calls','failures')]==[8,8,8,8,abort_count*2,0]
            results.append(dict(run=run.name,mode=mode,stream='abort-verdict.csv',**verdict))
            commands=rows(directory,'abort-commands.csv');assert len(commands)==40
            for trial in range(8):
                group={r['event']:r for r in commands if int(r['trial'])==trial}
                assert set(group)=={'first_held','second_refused','publish_refused','restart_refused','first_finished'}
                held=group['first_held'];token=int(held['old_token'])
                assert int(held['generation'])==token and token&1 and held['phase']=='4' and held['closed']=='1' and held['completed']==('2' if configuration.get('copy_ownership') else '1') and held['candidate_state']=='5'
                for event,result in (('second_refused',-16),('publish_refused',-16),('restart_refused',-11)):
                    record=group[event];assert int(record['result'])==result and record['generation']==held['generation'] and record['phase']=='4'
                    assert all(record[field]==held[field] for field in ('binding','closed','candidate_state','complete_transaction','complete_arrivals','old_storage','new_storage'))
                finished=group['first_finished'];assert finished['result']=='-5' and finished['phase']=='2' and finished['error']=='-5' and int(finished['generation'])==token+1 and finished['candidate_state']=='2'
                assert all(finished[field]==held[field] for field in ('binding','closed','completed','complete_arrivals','old_storage','new_storage'))
                before=struct.unpack('<QQQQQIi',bytes.fromhex(held['complete_transaction'])[:48])
                after=struct.unpack('<QQQQQIi',bytes.fromhex(finished['complete_transaction'])[:48])
                assert before[0]==token and after==before[:5]+(2,-5)
            abort_rows.extend(dict(run=run.name,mode=mode,**r) for r in commands)
    if abort_rows:write('abort-commands',abort_rows)
    copy_rows = []
    for run in (args.run,args.regression):
        configuration=json.loads(raw(run,'context.json'))
        if not configuration.get('copy_ownership'):continue
        source_count=336 if configuration.get('racing_arrivals') else 320
        for mode in ('native','compiled'):
            directory=run/mode;verdict=rows(directory,'copy-verdict.csv')[0]
            assert [int(verdict[k]) for k in ('trials','abort_refusals','publish_refusals','copy_refusals','restart_refusals','replay_refusals','source_calls','failures')]==[8,8,8,8,8,8,source_count,0]
            results.append(dict(run=run.name,mode=mode,stream='copy-verdict.csv',**verdict))
            commands=rows(directory,'copy-commands.csv');assert len(commands)==56
            for trial in range(8):
                group={r['event']:r for r in commands if int(r['trial'])==trial}
                assert set(group)=={'copy_held','abort_refused','publish_refused','copy_refused','restart_refused','copy_finished','replay_refused'}
                held=group['copy_held'];token=int(held['old_token'])
                assert held['phase']=='6' and held['closed']=='1' and held['completed']=='1' and int(held['generation'])==token and token&1 and held['candidate_state']=='5'
                for event,result in (('abort_refused',-16),('publish_refused',-16),('copy_refused',-16),('restart_refused',-11)):
                    r=group[event];assert int(r['result'])==result
                    assert all(r[k]==held[k] for k in ('generation','binding','closed','phase','error','completed','candidate_state','complete_transaction','complete_arrivals','old_storage','new_storage'))
                done=group['copy_finished'];assert done['result']=='0' and done['phase']=='1' and done['completed']=='2'
                assert all(done[k]==held[k] for k in ('generation','binding','closed','error','candidate_state','complete_arrivals'))
                before=bytes.fromhex(held['complete_transaction']);after=bytes.fromhex(done['complete_transaction'])
                cursor=struct.unpack('<QQQQQIi',before[:48]);assert struct.unpack('<QQQQQIi',after[:48])==cursor[:4]+(2,1,cursor[6]) and before[48:]==after[48:]
                old_before,new_before=bytes.fromhex(held['old_storage']),bytes.fromhex(held['new_storage'])
                old_after,new_after=bytes.fromhex(done['old_storage']),bytes.fromhex(done['new_storage'])
                if not trial%2:
                    assert old_before==old_after and new_after==new_before[:40]+bytes(8)+old_before[32:64]+new_before[80:]
                else:
                    assert new_before==new_after and new_before[40:48]==bytes(8) and old_after==old_before[:32]+new_before[48:80]+old_before[64:]
                replay=group['replay_refused'];assert replay['result']=='-22'
                assert all(replay[k]==done[k] for k in ('generation','binding','closed','phase','error','completed','candidate_state','complete_transaction','complete_arrivals','old_storage','new_storage'))
            copy_rows.extend(dict(run=run.name,mode=mode,**r) for r in commands)
    if copy_rows:write('copy-commands',copy_rows)
    retention_rows = {0:[],1:[]}
    for run in (args.run,args.regression):
        configuration=json.loads(raw(run,'context.json'))
        if not configuration.get('retention_ownership'):continue
        retention_source_calls=336 if configuration.get('racing_arrivals') else 320
        for mode in ('native','compiled'):
            directory=run/mode;verdict=rows(directory,'retention-verdict.csv')[0]
            assert [int(verdict[k]) for k in ('aborts','publications','abort_refusals','publish_refusals','copy_refusals','restart_refusals','source_calls','failures')]==[8,8,16,16,16,16,retention_source_calls,0]
            results.append(dict(run=run.name,mode=mode,stream='retention-verdict.csv',**verdict))
            records=rows(directory,'retention-commands.csv');assert len(records)==96
            retention_operations=rows(directory,'operations.csv')
            retention_offers=rows(directory,'offers.csv') if configuration.get('racing_arrivals') else []
            for record in records:
                data=bytes.fromhex(record['complete_arrivals']);assert len(data)==144
                for offset in (0,48,96):
                    value=struct.unpack('<QQQQQII',data[offset:offset+48])
                    completed=[r for r in retention_operations if int(r['operation'])==value[2]]
                    assert len(completed)==1 and int(completed[0]['acceptance'])==value[3]
                    issued=[r for r in retention_offers if int(r['operation'])==value[2]]
                    if issued:assert len(issued)==1 and int(issued[0]['acceptance'])==int(issued[0]['stored_acceptance'])==value[3]
            for publishing in (0,1):
                for trial in range(8):
                    group={r['event']:r for r in records if int(r['trial'])==trial and int(r['publishing'])==publishing}
                    assert set(group)=={'retention_held','abort_refused','publish_refused','copy_refused','restart_refused','retention_finished'}
                    held=group['retention_held'];token=int(held['old_token'])
                    assert int(held['generation'])==token and token&1 and held['phase']==str(5 if publishing else 4) and held['closed']=='1' and held['candidate_state']=='5'
                    assert int(held['completed'])==(4 if publishing else 2) and held['error']==('0' if publishing else '-5') and held['journal_state']==str(2 if publishing else 3)
                    for event,result in (('abort_refused',-16),('publish_refused',-16),('copy_refused',-16),('restart_refused',-11)):
                        r=group[event];assert int(r['result'])==result
                        assert all(r[k]==held[k] for k in ('generation','binding','closed','phase','error','completed','candidate_state','complete_transaction','complete_registration','complete_arrivals','old_storage','new_storage'))
                    done=group['retention_finished'];assert int(done['generation'])==token+1 and done['phase']==str(3 if publishing else 2) and done['result']==('0' if publishing else '-5')
                    assert done['candidate_state']==str(3 if publishing else 2) and done['closed']==str(0 if publishing else 1)
                    before=bytes.fromhex(held['complete_transaction']);after=bytes.fromhex(done['complete_transaction']);assert len(before)==len(after)==720
                    cursor=struct.unpack('<QQQQQIi',before[:48]);assert struct.unpack('<QQQQQIi',after[:48])==cursor[:5]+(3 if publishing else 2,cursor[6]) and before[48:]==after[48:]
                    reg_before=bytes.fromhex(held['complete_registration']);reg_after=bytes.fromhex(done['complete_registration']);assert len(reg_before)==len(reg_after)==512
                    assert reg_after[:24]==reg_before[:24] and struct.unpack('<Ii',reg_after[24:32])==(3 if publishing else 2,struct.unpack('<i',reg_before[28:32])[0]) and reg_after[32:]==after[240:]
                    assert all(done[k]==held[k] for k in ('error','completed','complete_arrivals','old_storage','new_storage'))
                    assert int(done['binding'])==(cursor[2] if publishing else cursor[1])
                retention_rows[publishing].extend(dict(run=run.name,mode=mode,**r) for r in records if int(r['publishing'])==publishing)
    for publishing,records in retention_rows.items():
        if records:write('retention-publication' if publishing else 'retention-abort',records)
    if regression_configuration.get('retention_ownership'):
        ownership=[]
        for mode in ('native','compiled'):
            records=rows(args.regression/mode,'runtime.csv')
            for trial in range(8):
                group={r['event']:r for r in records if int(r['trial'])==trial}
                for kind in ('abort','publication'):
                    entered=group[kind+'_retention_entry'];returned=group[kind+'_retention_returned']
                    assert entered['holder1']=='1' and entered['slot1']==entered['binding'] and int(entered['incarnation1'])>0
                    assert returned['holder1']==returned['slot1']==returned['holder0']==returned['slot0']=='0' and returned['incarnation1']==entered['incarnation1'] and returned['binding']==entered['binding']
                publication=group['publication_retention_entry']
                if trial%2:
                    reserved=group['retention_reserved_before_runtime_close']
                    assert reserved['closed']=='0' and reserved['holder1']=='4' and reserved['slot1']==reserved['binding']
                    assert publication['closed']=='1' and publication['incarnation1']==reserved['incarnation1'] and publication['slot1']==reserved['slot1']
                else:assert publication['closed']=='0'
            ownership.extend(dict(run=args.regression.name,mode=mode,**r) for r in records)
        write('retention-runtime',ownership)
    if args.retention_counterexample:
        diagnostic=[]
        for mode in ('native','compiled'):
            directory=args.retention_counterexample/mode
            assert raw(directory,'control.rc').strip()=='12' and raw(directory,'workload.rc').strip()=='143'
            verdict=rows(directory,'retention-counterexample.csv')[0];old_token,new_token=int(verdict['old_token']),int(verdict['new_token'])
            assert new_token>old_token and old_token&1 and new_token&1
            assert [int(verdict[k]) for k in ('old_result','phase','candidate_state','new_copy','writer_odd','failures')]==[-5,1,2,-116,1,0]
            records=rows(directory,'retention-commands.csv');assert len(records)==4
            group={r['event']:r for r in records};held=group['retention_held'];peer=group['peer_retained'];new=group['new_transaction'];late=group['old_retention_overwrites_new']
            assert held['phase']=='2' and held['candidate_state']=='5' and int(held['generation'])==old_token+1
            assert peer['result']=='-116' and peer['candidate_state']=='2'
            assert new['phase']==late['phase']=='1' and new['candidate_state']=='5' and late['candidate_state']=='2' and int(late['generation'])==new_token and late['result']=='-5'
            assert all(new[k]==late[k] for k in ('generation','binding','closed','complete_transaction','complete_arrivals','old_storage','new_storage'))
            before=bytes.fromhex(new['complete_registration']);after=bytes.fromhex(late['complete_registration'])
            assert len(before)==len(after)==512 and before[:24]==after[:24] and before[28:]==after[28:] and struct.unpack('<I',before[24:28])[0]==5 and struct.unpack('<I',after[24:28])[0]==2
            diagnostic.extend(dict(run=args.retention_counterexample.name,mode=mode,**r) for r in records)
        write('retention-counterexample',diagnostic)
    if args.copy_counterexample:
        diagnostic=[]
        for mode in ('native','compiled'):
            directory=args.copy_counterexample/mode
            assert raw(directory,'control.rc').strip()=='12' and raw(directory,'workload.rc').strip()=='143'
            verdict=rows(directory,'copy-counterexample.csv')[0]
            assert [int(verdict[k]) for k in ('abort_result','copy_result','post_abort_store','phase','completed','failures')]==[-5,-116,1,2,1,0]
            commands=rows(directory,'copy-commands.csv');assert len(commands)==3
            group={r['event']:r for r in commands};held=group['copy_held'];aborted=group['abort_completed'];late=group['store_after_abort'];token=int(verdict['token'])
            assert held['phase']=='1' and held['completed']=='1' and int(held['generation'])==token
            assert aborted['result']=='-5' and aborted['phase']=='2' and aborted['completed']=='1' and int(aborted['generation'])==token+1
            assert aborted['old_storage']==held['old_storage'] and aborted['new_storage']==held['new_storage']
            assert late['result']=='-116' and all(late[k]==aborted[k] for k in ('generation','binding','closed','phase','error','completed','candidate_state','complete_transaction','complete_arrivals','old_storage'))
            old=bytes.fromhex(late['old_storage']);before=bytes.fromhex(aborted['new_storage']);after=bytes.fromhex(late['new_storage'])
            assert before!=after and after==before[:40]+bytes(8)+old[32:64]+before[80:]
            diagnostic.extend(dict(run=args.copy_counterexample.name,mode=mode,**r) for r in commands)
        write('copy-counterexample',diagnostic)
    if args.abort_counterexample:
        diagnostic=[]
        for mode in ('native','compiled'):
            directory=args.abort_counterexample/mode
            assert raw(directory,'control.rc').strip()=='12' and raw(directory,'workload.rc').strip()=='143'
            verdict=rows(directory,'abort-counterexample.csv')[0]
            old_token,new_token=int(verdict['old_token']),int(verdict['new_token'])
            assert new_token>old_token and old_token&1 and new_token&1
            assert [int(verdict[k]) for k in ('second_abort','old_return','new_phase','new_generation_odd','failures')]==[-5,-5,2,0,0]
            commands=rows(directory,'abort-commands.csv');assert len(commands)==4
            group={r['event']:r for r in commands}
            held=group['first_held'];started=group['new_transaction_started'];finished=group['old_call_aborted_successor']
            assert held['phase']=='1' and int(held['generation'])==old_token
            assert started['phase']=='1' and int(started['generation'])==new_token and int(started['new_token'])==new_token
            assert finished['phase']=='2' and int(finished['generation'])==new_token+1 and finished['result']=='-5'
            assert all(started[field]==finished[field] for field in ('binding','closed','complete_arrivals','old_storage','new_storage'))
            assert struct.unpack('<Q',bytes.fromhex(finished['complete_transaction'])[:8])[0]==new_token
            diagnostic.extend(dict(run=args.abort_counterexample.name,mode=mode,**r) for r in commands)
        write('abort-counterexample',diagnostic)
    if args.defer_counterexample:
        diagnostic=[]
        for mode in ('native','compiled'):
            directory=args.defer_counterexample/mode
            assert raw(directory,'control.rc').strip()=='12' and raw(directory,'workload.rc').strip()=='143'
            verdict=rows(directory,'defer-counterexample.csv')[0]
            assert [int(verdict[k]) for k in ('release','retry','claimed','holders','failures')]==[0,-16,1,0,0]
            assert verdict['source_calls_before']==verdict['source_calls_after']
            state=rows(directory,'defer-states.csv')[0]
            assert state['event']=='pending' and state['result']=='0' and state['record_before']==state['record_after']
            before=struct.unpack('<QIIQ',bytes.fromhex(state['slot_before']));after=struct.unpack('<QIIQ',bytes.fromhex(state['slot_after']))
            assert before[1]==4 and after==(0,0,before[2],before[3])
            diagnostic.append(dict(run=args.defer_counterexample.name,mode=mode,**{**verdict,**state}))
        write('defer-counterexample',diagnostic)
    if args.completion_counterexample:
        diagnostic = []
        for mode in ('native','compiled'):
            directory=args.completion_counterexample/mode
            assert raw(directory,'control.rc').strip() == '12' and raw(directory,'workload.rc').strip() == '143'
            verdict=rows(directory,'completion-counterexample.csv')[0]
            assert [int(verdict[k]) for k in ('result','input_done','source_returned','peer_running','source_holder','peer_holder','failures')] == [-116,1,1,1,1,1,0]
            pair=rows(directory,'completion-pairs.csv')[0]
            old=struct.unpack('<QQQQQII',bytes.fromhex(pair['input_before']));new=struct.unpack('<QQQQQII',bytes.fromhex(pair['input_after']))
            assert old[5] == 2 and new == old[:5]+(3,old[6])
            assert pair['slot_before'] == pair['slot_after'] and pair['peer_before'] == pair['peer_after']
            assert verdict['result'] == pair['result']
            diagnostic.append(dict(run=args.completion_counterexample.name,mode=mode,**{**verdict,**pair}))
        write('completion-counterexample',diagnostic)
    if json.loads(raw(args.run, 'context.json')).get('racing_claims'):
        all_attempts, all_claims = [], []
        for mode in ('native', 'compiled'):
            directory = args.run / mode
            claim_attempts = rows(directory, 'claim-attempts.csv')
            claim_states = rows(directory, 'claim-states.csv')
            assert len(claim_attempts) == 16 and len(claim_states) == 8
            for state in claim_states:
                trial = int(state['trial'])
                pair = [r for r in claim_attempts if int(r['trial']) == trial]
                assert len(pair) == 2 and {r['actor'] for r in pair} == {'0', '1'}
                assert all(r['operation'] == state['operation'] and r['acceptance'] == state['acceptance'] and int(r['attempts']) >= 1 for r in pair)
                answers = [int(r['result']) for r in pair]
                assert sum(r > 0 for r in answers) == 1 and answers.count(-16) == 1
                before, after = bytes.fromhex(state['record_before']), bytes.fromhex(state['record_after'])
                assert len(before) == len(after) == 48
                previous = struct.unpack('<QQQQQII', before)
                claimed = struct.unpack('<QQQQQII', after)
                winner = next(r for r in answers if r > 0)
                assert previous[2] == int(state['operation']) and previous[3] == int(state['acceptance']) and previous[4:6] == (0, 1)
                assert claimed == previous[:4] + (winner, 2, previous[6])
                generation = int(state['generation_before'])
                assert not generation & 1 and winner == generation + 1 and int(state['generation_after']) == generation + 4
                slot_before = struct.unpack('<QIIQ', bytes.fromhex(state['slot_before']))
                slot_after = struct.unpack('<QIIQ', bytes.fromhex(state['slot_after']))
                assert slot_before[1] == 0 and slot_after[:3] == (int(state['binding']), 4, 2)
                if json.loads(raw(args.run, 'context.json')).get('slot_tokens') or json.loads(raw(args.run, 'context.json')).get('inventory_tickets'):
                    assert slot_after[3] == winner == int(state['incarnation_after']) and slot_after[3] > slot_before[3]
                else:
                    assert slot_after[3] == slot_before[3] + 1 == int(state['incarnation_after'])
                assert slot_before[3] == int(state['incarnation_before']) and state['holders'] == '4'
                assert state['source_calls_before'] == state['source_calls_after']
                observations = [r for r in rows(directory, 'arrivals.csv') if r['operation'] == state['operation']]
                published = next(r for r in observations if r['event'] == 'claimed_in_published_set')
                retained = next(r for r in observations if r['event'] == 'new_pending_survives_all_old_closes')
                completed = [r for r in rows(directory, 'operations.csv') if r['operation'] == state['operation']]
                assert len(completed) == 1 and published['complete_record'] == after.hex() and published['slot_version'] == state['binding']
                if json.loads(raw(args.run, 'context.json')).get('pending_handoff'):
                    reclaimed = [r for r in observations if r['event'] == 'claimed_in_published_set'][-1]
                    assert reclaimed['complete_record'] == retained['complete_record'] and reclaimed['slot_version'] == retained['slot_version'] != state['binding']
                    assert reclaimed['holders'] == retained['holders'] == '4' and int(reclaimed['claimant']) > winner
                    assert completed[0]['claimant'] == reclaimed['claimant'] and completed[0]['acceptance'] == state['acceptance']
                    assert int(completed[0]['source_calls']) == int(state['source_calls_before']) + 6
                else:
                    assert published['complete_record'] == retained['complete_record'] == after.hex()
                    assert published['holders'] == retained['holders'] == '4' and published['slot_version'] == retained['slot_version'] == state['binding']
                    assert completed[0]['claimant'] == str(winner) and int(completed[0]['source_calls']) == int(state['source_calls_before']) + 2
            all_attempts.extend(dict(mode=mode, **r) for r in claim_attempts)
            all_claims.extend(dict(mode=mode, **r) for r in claim_states)
        write('claim-attempts', all_attempts)
        write('claim-states', all_claims)
    if args.slot_counterexample:
        diagnostic, ticket_rows = [], []
        for mode in ('native', 'compiled'):
            directory = args.slot_counterexample / mode
            assert raw(directory, 'control.rc').strip() == '12' and raw(directory, 'workload.rc').strip() == '143'
            record = rows(directory, 'slot-counterexample.csv')[0]
            assert [int(record[k]) for k in ('token1', 'token2', 'accepted_cross_completions', 'scan_result', 'blockers', 'live_source_calls', 'failures')] == [1, 1, 2, 0, 0, 2, 0]
            unsafe_attempts = rows(directory, 'slot-tokens.csv')
            assert len(unsafe_attempts) == 1
            value = unsafe_attempts[0]
            assert value['first_returned'] == value['second_returned'] == '0'
            before, after = bytes.fromhex(value['before']), bytes.fromhex(value['after'])
            for index in (0, 24):
                old = struct.unpack('<QIIQ', before[index:index+24]);new = struct.unpack('<QIIQ', after[index:index+24])
                assert old[1] == 1 and old[3] == 1 and new[0] == new[1] == 0 and new[2:] == old[2:]
            diagnostic.append(dict(run=args.slot_counterexample.name, mode=mode, **record))
            ticket_rows.extend(dict(run=args.slot_counterexample.name, mode=mode, **r) for r in unsafe_attempts)
        write('slot-counterexample', diagnostic)
        write('slot-unsafe', ticket_rows)
    if json.loads(raw(args.run, 'context.json')).get('slot_tokens'):
        ticket_rows = []
        for mode in ('native', 'compiled'):
            directory = args.run / mode
            records = rows(directory, 'slot-tokens.csv')
            assert len(records) == 8
            for record in records:
                tokens = [int(record[k]) for k in ('token1', 'token2')]
                assert tokens[0] != tokens[1] and all(t > 0 and t & 1 for t in tokens)
                assert record['result1'] == record['result2'] == '-116'
                assert record['first_returned'] == record['second_returned'] == '0'
                assert record['before'] == record['after']
                value = bytes.fromhex(record['before']);assert len(value) == 48
                for ordinal in range(2):
                    slot = struct.unpack('<QIIQ', value[ordinal*24:(ordinal+1)*24])
                    assert slot[0] > 0 and slot[1:3] == (1, 2) and slot[3] == tokens[ordinal]
            for observation in rows(directory, 'arrivals.csv'):
                if observation['event'] == 'claimed_in_published_set':
                    assert observation['slot_incarnation'] == observation['claimant']
            ticket_rows.extend(dict(mode=mode, **r) for r in records)
        write('slot-tokens', ticket_rows)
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
            if run.name=='rt-retention-runtime-20261013-01':
                assert raw(run/'native','control.rc').strip()=='21' and raw(run/'native','workload.rc').strip()=='143' and not (run/'compiled').exists()
                attempt_source_calls=len(rows(run/'native','cpu-calls.csv'))*2;assert attempt_source_calls==44
                runtime=rows(run/'native','runtime.csv');assert runtime[-1]['event']=='saved_runtime_refuses' and runtime[-1]['closed']=='1' and runtime[-1]['holder1']=='0'
                attempts.append(dict(run=run.name,native_executed=True,compiled_executed=False,original_calls=attempt_source_calls,retention_new_entry_refused=True,reason='publication retention attempted a new runtime reservation after admission closed; pending entry must precede closure'))
                continue
            if run.name=='rt-retention-unsafe-20261013-01':
                assert raw(run/'native','control.rc').strip()=='22' and raw(run/'native','workload.rc').strip()=='143' and not (run/'compiled').exists()
                log=raw(run/'native','control.log');assert 'refused old abort still retains the terminal journal: -5 expected -116' in log
                assert len(rows(run/'native','cpu-calls.csv'))==2
                attempts.append(dict(run=run.name,native_executed=True,compiled_executed=False,original_calls=4,intended_retention_hold_established=False,reason='observer polled the preceding abort channel; native diagnostic reports unexpected ordering'))
                continue
            if run.name=='rt-abort-command-20261013-01':
                assert raw(run/'native','control.rc').strip()==raw(run/'native','workload.rc').strip()=='0'
                assert raw(run/'compiled','control.rc').strip()=='21' and raw(run/'compiled','workload.rc').strip()=='143'
                assert len(rows(run/'compiled','cpu-calls.csv'))==2
                attempts.append(dict(run=run.name,native_completed=True,compiled_original_calls=4,held_abort_executed=False,reason='syscall test interface rejects ctx_out; context is copied back through ctx_in'))
                continue
            if run.name.startswith('rt-completion-pair-unsafe-'):
                assert raw(run/'native','control.rc').strip()=='12' and raw(run/'compiled','control.rc').strip()=='4'
                assert raw(run/'native','workload.rc').strip()==raw(run/'compiled','workload.rc').strip()=='143'
                log=raw(run/'compiled','manager-verifier.log')
                assert 'R2 unbounded memory access' in log and 'processed 1673 insns' in log and "ebpfos_execution_change" in log
                attempts.append(dict(run=run.name,native_counterexample=True,compiled_source_executed=False,reason='slot selector reloaded after a call; retain checked pointer before the call',processed=1673))
                continue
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
            log = raw(run, 'failure.log')
            if 'libbpf.a' in log and 'no such file or directory' in log:
                reason = 'retired RT build tree removed the libbpf archive; no guest'
            elif 'incomplete type' in log or "hidden by a non-type declaration" in log:
                reason='host held-call lambda lacked its result type and the struct keyword; no guest'
            elif 'undefined reference to `native_abort_hold' in log:
                reason='host hold storage definition was in the excluded variant branch; no guest'
            elif "unused variable 'before'" in log:
                reason='host legacy-copy observation did not consume its saved cursor; no guest'
            elif 'unused-but-set-variable' in log:
                reason = 'host serial configuration had an unused claim-race flag; guard it with the claim mode; no guest'
            else:
                assert 'misleading indentation' in log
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
