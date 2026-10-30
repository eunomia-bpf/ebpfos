"""Controls for multiple boot defects and interacting replacement sets."""
import subprocess
import csv

from tools.aot.boot_bisect import (Runner, diagnose, diagnose_remainder,
                                  first_failure, output_difference)


def test_disjoint_failures_are_all_found_without_replaying_halves():
    seen = set()
    def evaluate(selections):
        results = []
        for names in selections:
            assert tuple(names) not in seen
            seen.add(tuple(names))
            results.append('panic' if 'bad-a' in names else
                           'wrong-output' if 'bad-b' in names else 'passed')
        return results
    # Runner caches verdicts; reflect that here so the traversal cannot
    # accidentally request a duplicate expensive build or KVM boot.
    cache = {}
    def cached(selections):
        missing = [s for s in selections if tuple(s) not in cache]
        cache.update(zip(map(tuple, missing), evaluate(missing)))
        return [cache[tuple(s)] for s in selections]
    culprits, groups = diagnose(['ok-a', 'bad-a', 'ok-b', 'bad-b'], cached)
    assert culprits == [dict(function='bad-a', behaviour='panic'),
                        dict(function='bad-b', behaviour='wrong-output')]
    assert groups == []


def test_passing_halves_do_not_clear_failing_union():
    def evaluate(selections):
        return ['hang' if 'left' in names and 'right' in names else 'passed'
                for names in selections]
    culprits, groups = diagnose(['left', 'right'], evaluate)
    assert culprits == []
    assert groups == [dict(functions=['left', 'right'], behaviour='hang',
                           cause='interaction: both halves pass')]


def test_link_failure_is_an_open_group_not_a_boot_culprit():
    culprits, groups = diagnose(['first', 'second'], lambda selections: ['link-error'])
    assert culprits == []
    assert groups == [dict(functions=['first', 'second'], behaviour='link-error')]


def test_unmasked_interaction_stays_open_without_an_infinite_retry():
    seen = []
    def evaluate(selections):
        seen.extend(map(tuple, selections))
        return ['panic' if 'bad' in names else
                'hang' if {'left', 'right'} <= set(names) else 'passed'
                for names in selections]
    result = diagnose_remainder(['bad', 'left', 'ok', 'right'], evaluate)
    assert result['culprits'] == [dict(function='bad', behaviour='panic')]
    assert result['remainder_verdict'] == 'hang'
    assert result['open_groups'] == [dict(functions=['left', 'ok', 'right'],
        behaviour='hang', cause='interaction: both halves pass')]
    assert ('left',) in seen and ('ok', 'right') in seen


def test_failed_remainder_link_stays_open():
    result = diagnose_remainder(['left', 'right'],
                                lambda selections: ['link-error']*len(selections))
    assert result == dict(culprits=[], remainder_verdict='link-error',
        open_groups=[dict(functions=['left', 'right'], behaviour='link-error')])


def test_passing_remainder_keeps_a_previously_failing_interaction():
    def evaluate(selections):
        return ['panic' if 'bad' in names else
                'hang' if {'left', 'right'} <= set(names) and 'mask' not in names
                else 'passed' for names in selections]
    result = diagnose_remainder(['left', 'right', 'bad', 'mask'], evaluate)
    assert result == dict(culprits=[dict(function='bad', behaviour='panic')],
        open_groups=[dict(functions=['left', 'right'], behaviour='hang',
                          cause='interaction: both halves pass')],
        remainder_verdict='passed')


def test_first_fault_precedes_secondary_panic():
    assert first_failure('boot\nBUG: bad access\nKernel panic: secondary', 'incomplete') == (
        'panic', 'BUG: bad access')
    assert first_failure('SeaBIOS\nboot stopped', 'incomplete') == ('hang', 'incomplete')
    assert first_failure('KVM start waiting: 5 GiB available', 'incomplete') == (
        'host-error', 'No firmware or kernel output: incomplete')
    verdict, detail = first_failure('SeaBIOS\nRT_COMPONENT_COMPLETE',
                                   "trial did not retain TSC: ['tsc-early', 'tsc-early']")
    assert verdict == 'host-error' and 'blocked workload' in detail


def test_output_difference_reports_first_stable_value_and_missing_rows():
    case = dict(name='syscalls', stable_csv_columns=[0, 1])
    assert output_difference(case, 'calls,3,123\n', 'calls,3,456\n') == ''
    assert output_difference(case, 'calls,3,123\n', 'calls,4,456\n') == (
        "syscalls row 1 column 1: native='3', AOT='4'")
    assert 'row 2' in output_difference(case, 'calls,3,123\n', 'calls,3,456\n\n')
    assert output_difference(dict(name='busybox'), 'EBPFOS\n1\n', 'EBPFOS\n2\n') == (
        "busybox line 2: native='1\\n', AOT='2\\n'")
    assert output_difference(dict(name='busybox'), 'EBPFOS\n', 'EBPFOS')


def test_legacy_csv_keeps_verdict_columns_without_collecting_coverage(tmp_path):
    runner = Runner.__new__(Runner)
    runner.records = tmp_path/'runs.csv'
    runner.records.write_text('trial,selected,verified,trusted,native,verdict,'
                              'first_bad_behaviour,phase,phase_seconds,raw\n')
    runner.record('trial', ['root'], dict(verdict='passed', detail='',
                  counts=dict(verified=99), seconds=1, raw='raw/trial'))
    row = next(csv.DictReader(runner.records.open()))
    assert row['verdict'] == 'passed' and row['raw'] == 'raw/trial'
    assert all(row[field] == '' for field in ('selected', 'verified', 'trusted', 'native'))


def test_split_keeps_outlined_dependencies_and_leaves_native_callees(tmp_path):
    entries = {}
    for name, body, new in [
        ('caller', 'extern int outlined(void); extern int native(void); '
                   'int caller(void) { return outlined()+native(); }', False),
        ('outlined', 'extern int leaf(void); int outlined(void) { return leaf(); }', True),
        ('leaf', 'int leaf(void) { return 7; }', True),
        ('native', 'int native(void) { return 9; }', False),
    ]:
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        source.write_text(body)
        subprocess.run(['clang-18', '-c', str(source), '-o', str(obj)], check=True)
        entries[name] = dict(function=name, object=str(obj), new=new)
    runner = Runner.__new__(Runner)
    runner.entries, runner.dependencies = entries, {}
    assert {e['function'] for e in runner.selection(['caller'])} == {'caller', 'outlined', 'leaf'}
