#!/usr/bin/env python3
"""Check scoped switch receipts and retain newly linked source artifacts."""
import argparse
import csv
import gzip
import io
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path


def read(path):
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == '.gz' else data


def records(path):
    return list(csv.DictReader(io.StringIO(read(path).decode())))


def write(path, rows, columns=None):
    columns = columns or list(rows[0])
    index = path.with_name(path.stem + '-parts.csv')
    if index.exists():
        for part in records(index):
            target = path.with_name(part['file'])
            if target != path:
                target.unlink(missing_ok=True)
        index.unlink()
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns,
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    if path.stat().st_size <= 1_000_000:
        return
    # Larger cohorts produce larger journals, not fewer receipts. Partition
    # whole CSV records and retain an index instead of truncating evidence.
    chunks, chunk, size = [], [], 0
    for row in rows:
        buffer = io.StringIO()
        csv.DictWriter(buffer, fieldnames=columns, lineterminator='\n').writerow(row)
        length = len(buffer.getvalue().encode())
        if chunk and size + length > 900_000:
            chunks.append(chunk)
            chunk, size = [], 0
        chunk.append(row)
        size += length
    if chunk:
        chunks.append(chunk)
    parts = []
    for index, chunk in enumerate(chunks):
        target = path if not index else path.with_name(path.stem + '-part' + str(index + 1) + path.suffix)
        with target.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
            writer.writeheader()
            writer.writerows(chunk)
        assert target.stat().st_size <= 1_000_000, target
        parts.append(dict(file=target.name, rows=len(chunk)))
    write(path.with_name(path.stem + '-parts.csv'), parts)


def verifier_stop(text):
    """Read the final checked path, not the earlier static disassembly."""
    lines = text.strip().splitlines()
    processed = next((re.search(r'processed (\d+) insns \(limit (\d+)\)', line)
                      for line in reversed(lines) if line.startswith('processed ')), None)
    end = next((i for i in range(len(lines) - 1, -1, -1)
                if lines[i].startswith('processed ')), len(lines))
    path = lines[:end]
    validating = [(i, re.match(r"Validating (.*?)\(\) func#(\d+)\.\.\.", line))
                  for i, line in enumerate(path)]
    validating = [(i, match) for i, match in validating if match]
    function = validating[-1][1][1] if validating else ''
    start = validating[-1][0] + 1 if validating else next(
        (i for i, line in enumerate(path) if re.match(r'0: R1=ctx\(\)', line)), len(path))
    instructions = [re.match(r'^\s*(\d+): \(([0-9a-f]{2})\) (.*)', line)
                    for line in path[start:]]
    instructions = [match for match in instructions if match]
    instruction = instructions[-1] if instructions else None
    operation = instruction[3].split(';', 1)[0].rstrip() if instruction else ''
    call = re.fullmatch(r'call (.+)', operation)
    return dict(checked_function=function,
                instruction=instruction[1] if instruction else '',
                operation=operation, call_target=call[1] if call else '',
                diagnostic=path[-1] if path else '',
                processed=processed[1] if processed else '',
                instruction_limit=processed[2] if processed else '')


def workload_retirement(folder, arm):
    """Check an observed process drain; old receipts establish no such claim."""
    path = folder / 'workload-lifecycle.csv.gz'
    if not path.exists():
        return None
    rows = records(path)
    required = ['subreaper', 'leader-reaped', 'children-empty',
                'bindings-restore', 'programs-release', 'programs-released']
    positions = []
    for event in required:
        matches = [i for i, row in enumerate(rows) if row['event'] == event]
        assert len(matches) == 1, (arm, event)
        positions.append(matches[0])
    assert positions == sorted(positions), (arm, 'program release preceded drain')
    assert all(int(row['error']) == 0 for row in rows), (arm, 'failed process drain')
    assert not any(row['event'] == 'retirement-withheld' for row in rows)
    descendants = [row for row in rows if row['event'] == 'descendant-reaped']
    assert all(positions[1] < i < positions[2] for i, row in enumerate(rows)
               if row['event'] == 'descendant-reaped')
    failed = sum(os.waitstatus_to_exitcode(int(row['wait_status'])) != 0
                 for row in descendants)
    return dict(arm=arm, owned_descendants_reaped=len(descendants),
                failed_descendants=failed, release_after_ECHILD=True,
                scope='controller-owned workload processes only')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'out', 'baseline', 'prepared', 'candidates', 'busybox']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    baseline = json.loads(read(args.baseline))
    prepared = json.loads(read(args.prepared))
    candidates = {r['function']: r for r in json.loads(read(args.candidates))}
    old = {r['function'] for r in baseline if r['status'] == 'emitted'}
    assert len(old) == len(baseline)
    kvm = args.run / 'kvm'
    links = {r['function']: r for r in records(kvm / 'compiled/linked.csv.gz')
             if r['linked'] == '1'}
    loads = {r['function']: r for r in records(kvm / 'compiled/functions.csv.gz')}
    retained = {name for name, row in loads.items()
                if row.get('retained_first') == '1' and name in links}
    retained_second = {name for name, row in loads.items()
                       if row.get('retained_second') == '1' and name in links}
    # The offered update may have failed admission or cold linking. Select the actual retained
    # first graph, never publish the rejected second artifact as current.
    selected_rows = {}
    for row in prepared:
        row = dict(row)
        if row['function'] in retained:
            row.pop('next_object', None)
            row.pop('next_fields', None)
        selected_rows[row['function']] = row
    selected_file = kvm / 'compiled/selected.csv.gz'
    selected_bindings = {r['function']: r for r in records(selected_file)} if selected_file.exists() else {}
    if selected_bindings:
        inputs = json.loads(read(kvm / 'input-files.json.gz'))
        for name, binding in selected_bindings.items():
            row = dict(selected_rows[name] if name in selected_rows else
                       next(r for r in baseline if r['function'] == name))
            for key in ['object', 'fields']:
                row[key] = inputs[Path(binding[key]).name]
                row.pop('next_' + key, None)
            row['status'] = 'emitted'
            selected_rows[name] = row
    assert old <= links.keys()
    total, new = len(links), links.keys() - old
    prior_rows = {r['function']: r for r in baseline}
    # Version two can replace an existing binding without adding a name.
    # Retain the tested second artifact, rather than silently exporting the
    # resident first version again after a successful paired update.
    updated = set()
    for row in selected_rows.values():
        name = row['function']
        if row['status'] != 'emitted' or name not in old or name not in links:
            continue
        compared = [(Path(row.get('next_' + key, row[key])), Path(prior_rows[name][key]))
                    for key in ['object', 'fields']]
        compared.append((compared[0][0].with_name('component-final.bc'),
                         compared[0][1].with_name('component-final.bc')))
        for selected, prior in compared:
            if selected.resolve() != prior.resolve() and selected.read_bytes() != prior.read_bytes():
                updated.add(name)
    oracle = None
    arms, workload, patches, journals, progress, receipts = [], [], [], [], [], []
    retirements = []
    refusals = []
    compiled_module_samples = Counter()
    snapshots_file = kvm / 'snapshots.json.gz'
    snapshots = json.loads(read(snapshots_file)) if snapshots_file.exists() else []
    offered = {(r['function'], r['object'], r['fields'],
                r.get('next_object', r['object']), r.get('next_fields', r['fields']))
               for snapshot in snapshots for r in snapshot if r['status'] == 'emitted'}
    for arm in ['native', 'compiled', 'failure']:
        folder = kvm / arm
        summary = json.loads(read(folder / 'summary.json.gz'))
        assert int(read(folder / 'controller.rc.gz')) == 0
        assert summary['errors'] == 0
        retirement = workload_retirement(folder, arm)
        if retirement:
            if summary['workload_ok']:
                assert retirement['failed_descendants'] == 0
            retirements.append(retirement)
        sampled = records(folder / 'sampled-spans.csv.gz') if (folder / 'sampled-spans.csv.gz').exists() else []
        assert summary['new_timing_samples'] == sum(bool(r['ns']) for r in sampled)
        if arm == 'compiled':
            compiled_module_samples.update(
                links.get(r['function'], {}).get('module')
                for r in sampled if r['ns'])
        assert summary['workload_ok'] == (arm != 'failure')
        loads = records(folder / 'functions.csv.gz')
        for load in loads:
            for copy in ['first', 'second']:
                if load['load_' + copy] == '0':
                    continue
                log = folder / (load['function'] + '-' + copy + '.verifier.gz')
                if log.is_file():
                    refusals.append(dict(arm=arm, function=load['function'], copy=copy,
                        load_rc=load['load_' + copy], log=str(log),
                        **verifier_stop(read(log).decode(errors='replace'))))
        # Admission and callable entry availability are separate outcomes.
        # A clean cold refusal leaves that function native; it need not abort
        # publication or rollback of the independently eligible residents.
        assert summary['admitted'] == sum(
            r['load_first'] == '0' or r['load_second'] == '0' for r in loads)
        assert summary['cold_failures'] == sum(
            (r['load_first'] == '0' or r['load_second'] == '0') and
            r['cold_link'] not in ['', '0']
            for r in loads)
        assert summary['load_failures'] == sum(
            r['load_first'] != '0' or r['load_second'] != '0' for r in loads)
        assert summary.get('offered_cold_failures', 0) == sum(
            r.get('offered_cold_link', '') not in ['', '0'] for r in loads)
        own = {r['function']: r for r in records(folder / 'linked.csv.gz')
               if r['linked'] == '1'}
        for load in loads:
            if load['cold_link'] not in ['', '0']:
                assert load['eligible'] == '0'
                assert load['function'] not in own
        kept = {r['function'] for r in loads if r.get('retained_first') == '1'}
        kept_second = {r['function'] for r in loads if r.get('retained_second') == '1'}
        assert summary.get('retained_residents', 0) == len(kept)
        assert summary.get('retained_seconds', 0) == len(kept_second)
        assert not kept & kept_second
        journal = records(folder / 'journal.csv.gz')
        if arm != 'native':
            # A dropped pending or already-active offer used to leave this
            # receipt below the feeder's threshold, blocking its successor.
            if snapshots:
                processed = int(read(folder / 'rt-processed.gz'))
                assert processed == len(offered), (arm, processed, len(offered))
                receipts.append(dict(arm=arm, distinct_offers=len(offered),
                                     processed_offers=processed))
            arrivals_file = folder / 'updates.csv.gz'
            arrivals = records(arrivals_file) if arrivals_file.exists() else []
            assert summary.get('update_attempts', 0) == len(arrivals)
            assert {int(r['attempt']) for r in arrivals} == set(range(1, len(arrivals) + 1))
            assert summary.get('update_load_failures', 0) == sum(r['load_rc'] != '0' for r in arrivals)
            assert summary.get('update_cold_failures', 0) == sum(
                r['load_rc'] == '0' and r['cold_rc'] != '0' for r in arrivals)
            assert summary.get('update_admitted', 0) == sum(
                r['load_rc'] == r['cold_rc'] == '0' for r in arrivals)
            assert summary.get('updates_applied', 0) == sum(r['applied'] == '1' for r in arrivals)
            assert own.keys() == links.keys()
            assert kept == retained
            assert kept_second == retained_second
            versions = {r['function']: r for r in records(folder / 'versions.csv.gz')}
            for name in kept:
                load = next(r for r in loads if r['function'] == name)
                assert load['load_first'] == load['cold_link'] == '0'
                assert (load['load_second'] != '0' or
                        load.get('offered_cold_link', '') not in ['', '0'])
                assert own[name]['first_target'] == own[name]['second_target']
                version = versions[name]
                assert version['first_object'] == version['second_object']
                assert version['first_fields'] == version['second_fields']
                assert version['first_btf_id'] == version['second_btf_id']
            for name in kept_second:
                load = next(r for r in loads if r['function'] == name)
                assert (load['load_first'] != '0' or
                        (load.get('offered_cold_link', '') not in ['', '0'] and
                         load.get('first_only_cold_link', '') not in ['', '0']))
                assert load['load_second'] == load['cold_link'] == '0'
                if 'second_only_cold_link' in load:
                    assert load['second_only_cold_link'] == '0'
                assert load['eligible'] == '1' and name in own
                assert own[name]['first_target'] == own[name]['second_target']
                version = versions[name]
                assert version['first_object'] == version['second_object']
                assert version['first_fields'] == version['second_fields']
                assert version['first_btf_id'] == version['second_btf_id']
            assert summary['linked_in_place'] == summary['peak_active'] == total
            assert summary['rolled_back'] == total
            for wave in range(summary['waves']):
                final = next((r for r in journal if r['step'] == f'wave{wave}-final-state'), None)
                if final:
                    assert final['active_version'] in ['1', '2']
                stages = [('invalid', '-1'), ('open', '0'), ('publish', '1'),
                          ('final-state', final['active_version']) if final else ('update', '2'),
                          ('close', '-1')]
                for stage, version in stages:
                    receipt = next(r for r in journal
                                   if r['step'] == f'wave{wave}-{stage}')
                    assert receipt['transport_rc'] == '0'
                    assert receipt['active_version'] == version
                    result = int(receipt['result'])
                    assert result < 0 if stage == 'invalid' else result == 0
                suffix = ('workload-failure-rollback' if arm == 'failure'
                          else 'restore-native')
                rollback = next(r for r in journal
                                if r['step'] == f'wave{wave}-{suffix}')
                assert rollback['transport_rc'] == rollback['result'] == '0'
                assert rollback['active_version'] == '0'
        for row in records(folder / 'entry-bytes.csv.gz'):
            assert row['matched'] == '1'
            version, target = int(row['version']), ''
            if version:
                code = int(row['word0']).to_bytes(8, 'little')
                assert code[0] == 0xe9
                target = (int(row['trace_address']) + 5 +
                          int.from_bytes(code[1:5], 'little', signed=True)) % 2**64
                key = 'first_target' if version == 1 else 'second_target'
                assert target == int(row['target'])
                if row.get('dump_prefix'):
                    exports = records(folder / (row['dump_prefix'] + '.exports.csv.gz'))
                    actual = next(r for r in exports if r['function'] == row['function'])
                    assert target == int(actual['address'])
                else:
                    assert target == int(own[row['function']][key])
            patches.append(dict(arm=arm, **row, decoded_target=target))
        text = read(folder / 'workload.log.gz').decode()
        blocks = list(re.finditer(
            r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',
            text, re.S))
        assert blocks and all(m[4] == '0' for m in blocks)
        if oracle is None:
            oracle = blocks[0][3]
        assert all(m[3] == oracle for m in blocks)
        final = sum(int(m[2]) == total for m in blocks)
        tail = text[blocks[-1].end():]
        if arm == 'compiled':
            assert final and not tail
        workload.append(dict(arm=arm, complete_blocks=len(blocks),
            final_cohort_blocks=final, complete_bodies_equal_native=True,
            partial_tail_bytes=len(tail)))
        arms.append(dict(arm=arm, **summary))
        journals.extend(dict(arm=arm, **r) for r in journal)
        progress.extend(dict(arm=arm, **r) for r in records(folder / 'progress.csv.gz'))
    if retirements:
        assert len(retirements) == 3, 'mixed process-drain and legacy arms'
        write(args.out / 'workload-retirement.csv', retirements)
    for name, rows in [('arms', arms), ('workload', workload),
                       ('entry-bytes', patches), ('journals', journals),
                       ('progress', progress)]:
        if name == 'entry-bytes' and len(rows) > 4000:
            parts = []
            for offset in range(0, len(rows), 2000):
                filename = name + ('' if not offset else '-part' + str(offset // 2000 + 1)) + '.csv'
                chunk = rows[offset:offset + 2000]
                write(args.out / filename, chunk)
                parts.append(dict(file=filename, checks=len(chunk)))
            write(args.out / 'entry-byte-parts.csv', parts)
        else:
            write(args.out / (name + '.csv'), rows)
    if (kvm / 'compiled/updates.csv.gz').exists():
        update_rows = [dict(arm=arm, **row) for arm in ['compiled', 'failure']
                       for row in records(kvm / arm / 'updates.csv.gz')]
        if update_rows:
            write(args.out / 'update-admissions.csv', update_rows)
    if receipts:
        write(args.out / 'offer-receipts.csv', receipts)
    if refusals:
        write(args.out / 'load-refusals.csv', refusals)

    members = {r['function'] for r in records(args.busybox)}
    write(args.out / 'functions.csv', [dict(**row, newly_linked=name in new,
        updated=name in updated, retained_first=name in retained,
        retained_second=name in retained_second,
        jit_version=int(selected_bindings[name]['active_generation']) if name in selected_bindings else
            (2 if name in updated and name not in retained else 1),
        canonical_BusyBox_member=name in members, execution_hits='not measured',
        per_function_differential='not measured', per_call_median_ns='',
        per_call_tail_ns='', binding_jump_instructions=1)
        for name, row in sorted(links.items())])
    modules = Counter(r['module'] for r in links.values())
    prior = Counter(r['module'] for r in baseline)
    write(args.out / 'modules.csv', [dict(module=m, prior_linked=prior[m],
        linked_in_place=n, newly_linked=n-prior[m],
        retained_first=sum(links[name]['module'] == m for name in retained),
        retained_second=sum(links[name]['module'] == m for name in retained_second),
        updated=sum(links[name]['module'] == m for name in updated),
        new_timing_samples=compiled_module_samples[m])
        for m, n in sorted(modules.items())])
    loads = {r['function']: r for r in records(kvm / 'compiled/functions.csv.gz')}
    outcomes = []
    for row in prepared:
        name = row['function']
        load = loads.get(name, {})
        reason = row.get('reason', '')
        directory = args.run / 'prepare' / str(candidates[name].get('id', name))
        if row['status'] != 'emitted':
            sites = directory / 'component/entry-sites.json.gz'
            closure = directory / 'component/closure-selection.json.gz'
            if sites.is_file():
                reason = json.dumps(json.loads(read(sites)).get('refused', []))
            elif closure.is_file():
                reason = json.dumps(json.loads(read(closure)).get('refused', []))
            elif row.get('stage') in ['source-fields', 'image-link', 'native-boundary']:
                log = directory / (row['stage'] + '.log.gz')
                if log.is_file():
                    lines = read(log).decode(errors='replace').splitlines()
                    errors = [line for line in lines
                              if line.startswith(('image-link:', 'LLVM ERROR:'))]
                    reason = ' | '.join(errors or lines[-3:])
        if name in loads and (name not in links or name in retained or name in retained_second):
            if load.get('cold_link', '') not in ['', '0'] and load.get('load_first') == '0':
                reason = 'cold link refused: ' + load['cold_link']
            elif name in retained_second and load.get('load_first') == '0':
                reason = ('first graph export/callable resolution refused: ' +
                          load.get('first_only_cold_link', '') +
                          '; independently callable second selected')
            elif load.get('offered_cold_link', '') not in ['', '0']:
                reason = 'offered cold link refused: ' + load['offered_cold_link']
            else:
                log = kvm / 'compiled' / (name + ('-second' if name in retained else '-first') + '.verifier.gz')
                if log.is_file():
                    reason = ' | '.join(read(log).decode(errors='replace').strip().splitlines()[-6:])
        outcomes.append(dict(function=name, source_file=candidates[name].get('source_file', ''),
            emitted=row['status'] == 'emitted', linked=name in links,
            newly_linked=name in new, updated=name in updated,
            retained_first=name in retained, retained_second=name in retained_second,
            offered_update='next_object' in row,
            offered_update_accepted=(name in links and name not in retained)
                if 'next_object' in row else '',
            stage=row.get('stage', ''), load_first=load.get('load_first', ''),
            load_second=load.get('load_second', ''),
            cold_link=load.get('cold_link', ''), eligible=load.get('eligible', ''),
            offered_cold_link=load.get('offered_cold_link', ''),
            first_only_cold_link=load.get('first_only_cold_link', ''),
            second_only_cold_link=load.get('second_only_cold_link', ''), reason=reason))
    write(args.out / 'candidates.csv', outcomes)
    current = {r['function']: r for r in baseline}
    for row in selected_rows.values():
        if row['function'] not in new | updated:
            # Relinking an image can move native entry text without changing
            # a BPF object's bytes, field table or native type IDs. Preserve
            # the actual prepared entry coordinates even when its executable
            # triple remains at the preceding canonical paths.
            if row['function'] in links and 'site' in row:
                current[row['function']] = dict(current[row['function']], site=row['site'])
            continue
        source = Path(row.get('next_object', row['object'])).parent
        target = args.run.resolve() / 'artifacts' / row['function']
        target.mkdir(parents=True, exist_ok=True)
        inputs = {'component.o': Path(row.get('next_object', row['object'])),
                  'fields.tsv': Path(row.get('next_fields', row['fields'])),
                  'component-final.bc': source / 'component-final.bc'}
        inputs.update({name: source / name for name in ['native-abi.json', 'entry-sites.json']
                       if (source / name).is_file()})
        for name, artifact in inputs.items():
            destination = target / name
            if not (destination.exists() and artifact.samefile(destination)):
                shutil.copyfile(artifact, destination)
        # Completed producers retain the executable/authority/IR triple. The
        # consumed entry site is already in the ready row; old diagnostic
        # reports may have retired and are not needed by the cold linker.
        selected = dict(row, object=str(target / 'component.o'),
                        fields=str(target / 'fields.tsv'))
        selected.pop('next_object', None)
        selected.pop('next_fields', None)
        current[row['function']] = selected
    assert current.keys() == links.keys()
    (args.run / 'current-functions.json.gz').write_bytes(
        gzip.compress(json.dumps(list(current.values())).encode(), mtime=0))
    plan = kvm / 'sample-plan.json.gz'
    if plan.exists() and json.loads(read(plan)):
        from ondemand_samples import report
        report(kvm, args.out, quiet=True)
    print(json.dumps(dict(linked=total, new=sorted(new), updated=sorted(updated), modules=modules,
        BusyBox=len(links.keys() & members), entry_checks=len(patches), workload=workload)))


if __name__ == '__main__':
    main()
