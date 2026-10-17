#!/usr/bin/env python3
"""Report installed entries and observed calls separately, without a timing study."""
import argparse
from collections import defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
OUTPUT = HERE


def text(base, name):
    return gzip.decompress((base / (name + '.gz')).read_bytes()).decode()


def rows(base, name):
    return list(csv.DictReader(io.StringIO(text(base, name))))


def write(category, name, data):
    if not data:
        return
    path = OUTPUT / category / ('linked-coverage-' + name + '.csv')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    assert path.stat().st_size <= 1_000_000, path


def main():
    global OUTPUT
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--output-root', type=Path, help='write a separate cohort without replacing historical tables')
    p.add_argument('--previous-functions', type=Path,
                   help='earlier function-name table for new-member labels, not transferred execution evidence')
    p.add_argument('--arm', action='append', choices=['native-counted', 'compiled-counted'])
    a = p.parse_args()
    OUTPUT = a.output_root or HERE
    labels = {r['function']: r for r in rows(a.raw, 'cohort-labels.csv')}
    prior = {r['function'] for r in csv.DictReader(
        (a.previous_functions or HERE / 'coverage/catalog-cohort-entries.csv').open())}
    entries = {name: dict(function=name, module=r['module'],
                         canonical_BusyBox_member=int(r['canonical_BusyBox_member']),
                         new_to_eval_cohort=int(name not in prior), native_fixed_calls=0,
                         first_fixed_calls=0, second_fixed_calls=0,
                         native_all_calls=0, first_all_calls=0, second_all_calls=0, native_busybox_calls=0,
                         first_busybox_calls=0, second_busybox_calls=0,
                         native_recursion_misses=0, first_recursion_misses=0, second_recursion_misses=0)
               for name, r in labels.items()}
    data = {n: [] for n in ['completions', 'checks', 'entries', 'admissions', 'attempts',
                            'requests', 'jobs', 'hits', 'attachments', 'misses', 'calls', 'probes', 'observer-loss']}
    outputs = defaultdict(set)
    arms = a.arm or ['native-counted', 'compiled-counted']
    for arm in arms:
        base = a.raw / arm
        s = json.loads(text(base, 'summary.json'))
        assert int(text(base, 'controller.rc')) == s['errors'] == 0
        assert s['functions'] == len(labels)
        assert text(base, 'clock-before').strip() == text(base, 'clock-after').strip() == 'tsc'
        command = json.loads(text(a.raw, arm + '-command.json'))
        patches = rows(base, 'entry-bytes.csv')
        assert all(r['matched'] == '1' and None not in r for r in patches)
        data['entries'].extend(dict(arm=arm, **r) for r in patches)
        checks = rows(base, 'checks.csv')
        assert all(r['passed'] == '1' for r in checks)
        data['checks'].extend(dict(arm=arm, **r) for r in checks)
        attached = rows(base, 'count-attachments.csv')
        assert len(attached) == len(labels) * (1 if s['native'] else 2)
        assert all(r['rc'] == '0' for r in attached)
        data['attachments'].extend(dict(arm=arm, **r) for r in attached)
        misses = rows(base, 'observer-misses.csv')
        # Counted mode attaches one count program per object. Both tables are
        # emitted in successful Watch insertion order; program IDs need not be sequential.
        assert len(misses) == len(attached)
        for attachment, loss in zip(attached, misses):
            data['observer-loss'].append(dict(arm=arm, **attachment, **loss))
            prefix = 'native' if attachment['version'] == '0' else 'first' if attachment['version'] == '1' else 'second'
            entries[attachment['function']][prefix + '_recursion_misses'] += int(loss['recursion_misses'])
        data['misses'].append(dict(arm=arm, programs=len(misses),
                                   recursion_misses=sum(int(r['recursion_misses']) for r in misses)))
        data['completions'].append(dict(arm=arm, native=s['native'],
            installed=0 if s['native'] else len(labels), selected_functions=len(labels),
            controller_errors=s['errors'], checks=len(checks), entry_checks=len(patches),
            counter_attachments=len(attached), image_sha256=command['image_sha256']))
        for r in rows(base, 'hits.csv'):
            value = int(r['entries'])
            prefix = 'native' if r['version'] == '0' else 'first' if r['version'] == '1' else 'second'
            entries[r['function']][prefix + '_all_calls'] += value
            if value:
                data['hits'].append(dict(arm=arm, **r))
            if r['phase'] == '2':
                entries[r['function']][prefix + '_fixed_calls'] += value
        work = rows(base, 'workloads.csv')
        assert len(work) == 32 and all(r['rc'] == '0' for r in work)
        for r in work:
            data['jobs'].append(dict(arm=arm, **{k: r[k] for k in ['sequence', 'version', 'workload', 'rc']}))
            outputs[r['workload']].add(text(base, 'work-' + r['sequence'] + '-' + r['workload'] + '.log'))
        calls = rows(base, 'workload-calls.csv')
        assert len(calls) == len(labels) * len(work)
        for r in calls:
            value = int(r['calls'])
            assert r['lookup_rc'] == '0' and int(r['after']) - int(r['before']) == value >= 0
            if value:
                data['calls'].append(dict(arm=arm, **r))
            if r['workload'] == 'busybox':
                prefix = 'native' if r['version'] == '0' else 'first' if r['version'] == '1' else 'second'
                entries[r['function']][prefix + '_busybox_calls'] += value
        for r in rows(base, 'switch.csv'):
            data['requests'].append(dict(arm=arm, **{k: r[k] for k in
                ['step', 'operation', 'from', 'to', 'transport_rc', 'result', 'state']}))
        if not s['native']:
            invalid = text(base, 'invalid.verifier')
            assert "invalid mem access 'scalar'" in invalid
            processed = re.search(r'processed (\d+) insns \(limit (\d+)\)', invalid)
            data['probes'].append(dict(arm=arm, kind='bare_scalar_address_not_Linux_replacement',
                processed_instructions=processed[1], instruction_limit=processed[2],
                diagnostic="invalid mem access 'scalar'"))
            for name in labels:
                for version, suffix in [('1', 'first'), ('2', 'second')]:
                    stem = name + '-' + suffix
                    export = next(r for r in rows(base, stem + '.exports.csv') if r['function'] == name)
                    match = re.findall(r'processed (\d+) insns \(limit (\d+)\)', text(base, stem + '.verifier'))
                    data['admissions'].append(dict(function=name, module=labels[name]['module'],
                        version=version, accepted=1, root_jit_bytes=export['jit_bytes'],
                        processed_instructions=match[-1][0] if match else '',
                        instruction_limit=match[-1][1] if match else ''))
                    for r in rows(base, stem + '.load-attempts.csv'):
                        data['attempts'].append(dict(function=name, version=version, **r))
    assert all(len(values) == 1 for values in outputs.values())
    assert len({r['image_sha256'] for r in data['completions']}) == 1
    modules = []
    for module in sorted({r['module'] for r in entries.values()}):
        rs = [r for r in entries.values() if r['module'] == module]
        modules.append(dict(module=module, installed=len(rs),
            source_functions_fixed_census=827 if module == 'kernel/sched' else '',
            canonical_BusyBox_members=sum(r['canonical_BusyBox_member'] for r in rs),
            new_to_eval_cohort=sum(r['new_to_eval_cohort'] for r in rs),
            native_fixed_observed=(sum(r['native_fixed_calls'] > 0 for r in rs)
                                   if 'native-counted' in arms else ''),
            compiled_fixed_observed=sum(r['first_fixed_calls'] + r['second_fixed_calls'] > 0 for r in rs),
            compiled_any_observed=sum(r['first_all_calls'] + r['second_all_calls'] > 0 for r in rs),
            native_busybox_observed=(sum(r['native_busybox_calls'] > 0 for r in rs)
                                     if 'native-counted' in arms else ''),
            compiled_busybox_observed=sum(r['first_busybox_calls'] + r['second_busybox_calls'] > 0 for r in rs)))
    if 'native-counted' not in arms:
        for row in entries.values():
            for key in row:
                if key.startswith('native_'):
                    row[key] = ''
    candidates = [dict(**r, changed_policy_benefit='not_measured_in_this_cohort',
                       existing_agent_proposal=int(r['function'] == 'is_mergeable_anon_vma'))
                  for r in entries.values() if r['module'] != 'kernel/sched']
    for category, names in [('safety', ['completions', 'checks', 'entries', 'admissions', 'attempts', 'probes']),
                             ('coverage', ['hits', 'attachments', 'misses', 'calls', 'observer-loss']),
                             ('overhead', ['jobs']), ('switching', ['requests'])]:
        for name in names:
            write(category, name, data[name])
    write('coverage', 'functions', list(entries.values()))
    write('coverage', 'modules', modules)
    write('usefulness', 'ordinary', candidates)
    observed = [r for r in entries.values() if r['first_fixed_calls'] + r['second_fixed_calls'] > 0]
    summary = dict(guests=len(arms), jobs=len(data['jobs']), installed=len(labels), modules=len(modules),
        installed_canonical=sum(r['canonical_BusyBox_member'] for r in entries.values()),
        compiled_fixed_observed=len(observed),
        compiled_fixed_canonical=sum(r['canonical_BusyBox_member'] for r in observed),
        compiled_fixed_ordinary=sum(r['module'] != 'kernel/sched' for r in observed),
        compiled_any_observed=sum(r['first_all_calls'] + r['second_all_calls'] > 0 for r in entries.values()),
        newly_evaluated_installed=sum(r['new_to_eval_cohort'] for r in entries.values()),
        newly_evaluated_observed=sum(r['new_to_eval_cohort'] for r in observed),
        entry_checks=len(data['entries']), admissions=len(data['admissions']),
        checks=len(data['checks']), recursion_misses=sum(r['recursion_misses'] for r in data['misses']),
        extra_log_attempts=sum(r['retry'] == '1' for r in data['attempts']), module_counts=modules)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
