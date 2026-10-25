#!/usr/bin/env python3
"""Extract actual entry counts, shared-state checks and framework outcomes."""
import argparse
import csv
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan

here = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, default=Path('results/rt-shared-mm-changing-groups-20261024-01'))
p.add_argument('--out', type=Path, default=here / 'results.csv')
a = p.parse_args()
r = a.raw
raw = r / 'matched'
def value(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):
    return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))

rows = []
def add(kind, metric, count, detail='', group='', function='', version=''):
    rows.append(dict(kind=kind, group=group, function=function, version=version,
                     metric=metric, value=count, detail=detail))

plan = value(raw / 'plan.json.gz')
check_plan(plan, raw)
requests = [json.loads(v) for v in gzip.decompress((raw / 'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
replies = [json.loads(v) for v in gzip.decompress((raw / 'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
assert len(requests) == len(replies) == 13
assert replies[2]['errno'] == -125 and replies[2]['bindings'] == replies[1]['bindings'] == replies[3]['bindings']
assert replies[2]['history_depth'] == replies[1]['history_depth'] == replies[3]['history_depth'] == 1
assert replies[4]['bindings'] == replies[7]['bindings'] == replies[8]['bindings']
assert replies[-1]['bindings'] == [] and replies[-1]['history_depth'] == 0
assert value(raw / 'session-0-transactions.json.gz')['active'] == {}
assert all(v['equal'] for v in value(raw / 'differential.json.gz'))
add('framework', 'complete_batches', 2, 'three existing exports per batch; every offered object rechecked in task entry context')
add('framework', 'mixed_refusals', 1, 'two unadmitted filesystem credential setters refuse; old bindings and history preserved')
add('framework', 'rollback_restored_bindings', 3, 'unlink followed by rollback restores the complete second batch')
add('scope', 'new_function_names', 0, 'newly loaded versions of already-linked exports')

counts = table(raw / 'compiled/session-0/call-counts-pid.csv.gz')
names = ['__x64_sys_getgroups', '__x64_sys_umask', '__x64_sys_personality']
views = [{v['function']: int(v['version']) for v in view['bindings']}
         for view in replies[5]['inherited_views']]
assert len(views) == 2 and all(set(view) == set(names) for view in views)
checks = files = setters = 0
for arm in ['native', 'compiled']:
    details = table(raw / arm / 'shared-selection-details.csv.gz')
    assert len(details) == 2 and {int(v['group']) for v in details} == {0, 1}
    summary = table(raw / arm / 'shared-selection.csv.gz')[0]
    assert int(summary['groups']) == 2 and int(summary['shared_histories']) == 192 and int(summary['errors']) == 0
    for v in details:
        group = int(v['group'])
        assert v['pid'] == v['tid'] == v['pgrp'] and int(v['clone_flags']) == 1809
        assert int(v['rounds']) == int(v['file_checks']) == int(v['group_sets']) == 192
        assert int(v['group_queries']) == 1152 and int(v['personality_calls']) == 193
        assert int(v['umask_calls']) == (576 if group else 192)
        assert [int(v['phase' + str(i) + '_queries']) for i in range(3)] == [384] * 3
        checks += int(v['checks'])
        files += int(v['file_checks'])
        setters += int(v['group_sets'])
        if arm == 'native':
            continue
        for function, key in zip(names, ['group_queries', 'umask_calls', 'personality_calls']):
            selected = [row for row in counts if row['tgid'] == v['pid'] and row['function'] == function]
            old, new = views[0][function], views[1][function]
            assert old != new
            expected = {new: int(v[key])} if group else {old: 768, new: 384} if key == 'group_queries' else {old: 128, new: 64} if key == 'umask_calls' else {old: 129, new: 64}
            actual = {version: sum(int(row['calls']) for row in selected if int(row['version']) == version)
                      for version in {int(row['version']) for row in selected}}
            assert actual == expected, (function, group, actual, expected)
            for version, number in sorted(actual.items()):
                add('observed entry', 'calls', number, 'PID/PGRP=' + v['pid'], group, function, version)

assert checks == sum(int(table(raw / arm / 'shared-selection.csv.gz')[0]['checks']) for arm in ['native', 'compiled'])
add('shared state', 'assertions_both_guests', checks, 'all output sentinels, zero/count queries, too-small sizes, partial EFAULT prefixes and personality checked')
add('shared state', 'workload_group_changes_both_guests', setters, 'native credential writer; zero through sixteen IDs, including duplicates; no setter admission credit')
add('shared state', 'file_modes_checked_both_guests', files, 'real O_CREAT under shared fs umask after concurrent compiled mask writes')
add('shared state', 'shared_umask_histories_both_guests', 384, 'both possible serialized orders accepted; each old value and final value checked')
programs = replies[-1]['programs']
assert len(programs) == 9 and all(not v['resident'] and v['lookup_errno'] == -2 for v in programs)
add('retirement', 'root_program_ids_absent_after_drain', len(programs), 'all task views, loader and observer leases released before final lookup')
for path in sorted((raw / 'compiled/session-0').glob('candidate*.verifier.gz')):
    work = re.findall(r'processed (\d+) insns \(limit 1000000\)', gzip.decompress(path.read_bytes()).decode())
    assert work
    add('runtime admission', 'processed_instructions', int(work[-1]), str(path))
add('identity', 'compiler', value(r / 'compiler-identity-command.json.gz')['stdout'].splitlines()[0])
add('identity', 'kernel', gzip.decompress((raw / 'compiled/version.gz').read_bytes()).decode().strip())
failure = r / 'native-size-query-refusal'
assert not (failure / 'compiled-command.json.gz').exists()
assert gzip.decompress((failure / 'native/launch.rc.gz').read_bytes()).decode().strip() == '2'
add('retained failure', 'native_fixture_failures', 1, 'initial size zero expectation was wrong: getgroups(0, buffer) returns the count; native stopped before compiled launch')
add('retained failure', 'host_build_failures', 1, 'historical include directory missing; current kernel tools headers build the final client')
add('scope', 'KVM_boots', 3, 'one failed native fixture plus final native and compiled guests')
add('scope', 'new_timing_measurements', 0, 'prior mixed-version application benefit and combined-uniform group-query negative remain separate')
with a.out.open('w') as f:
    writer = csv.DictWriter(f, fieldnames=['kind', 'group', 'function', 'version', 'metric', 'value', 'detail'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
print(json.dumps(dict(rows=len(rows), checks=checks, file_modes=files, group_changes=setters)))
