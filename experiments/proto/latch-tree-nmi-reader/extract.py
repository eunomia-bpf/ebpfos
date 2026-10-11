#!/usr/bin/env python3
"""Extract complete guest records; the original compressed log stays intact."""
import argparse, csv, gzip, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NMI = ('nmi_id nodes operation repeat stage cpu key budget sequence copy expected source answer '
       'source_visits calls pending actions retries trace_bad early_publication watchdog '
       'context_bad sequence_changed writer_changed odd_polls writer_progress wrong_copy bad').split()
RETRY = ('nodes operation key budget old_sequence new_sequence old_answer source answer '
         'parity_only_answer calls_to_validate calls pending actions retries early_publication watchdog bad').split()

def read(out, name):
    return gzip.decompress((out / name).read_bytes()).decode()

def write(name, fields, rows):
    path = HERE / name
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    if path.stat().st_size > 1000000:
        raise RuntimeError('CSV too large: ' + name)

def records(log, prefix, fields):
    rows = []
    for line in log.splitlines():
        if prefix not in line:
            continue
        data = line.split(prefix, 1)[1].split(',')
        if len(data) != len(fields):
            raise RuntimeError('Incomplete record: ' + line)
        rows.append(dict(zip(fields, map(int, data))))
    return rows

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    out = p.parse_args().out.resolve()
    log = read(out, 'native/kernel.log.gz')
    nmi = records(log, 'PX_LATCH_NMI,', NMI)
    retry = records(log, 'PX_LATCH_RETRY,', RETRY)
    assert len(nmi) == 2016 and len(retry) == 24
    assert {(r['nmi_id'], r['budget']) for r in nmi} == {
        (i, b) for i in range(672) for b in [1, 4, 16]}
    assert all(r['bad'] == 0 for r in nmi + retry)
    assert all(r['sequence'] & 1 == r['copy'] for r in nmi)
    assert all(r['new_sequence'] == r['old_sequence'] + 2 for r in retry)
    assert all(r['source'] != r['parity_only_answer'] for r in retry)
    assert 'PX_LATCH_COMPLETE,672,2016,24,0' in log
    write('nmi.csv', NMI, nmi)
    write('validation.csv', RETRY, retry)
    summary = []
    for stage in range(6):
        for budget in [1, 4, 16]:
            rows = [r for r in nmi if r['stage'] == stage and r['budget'] == budget]
            summary.append(dict(stage=stage, budget=budget, rows=len(rows),
                pending=sum(r['pending'] for r in rows),
                max_calls=max(r['calls'] for r in rows),
                max_actions=max(r['actions'] for r in rows),
                max_source_visits=max(r['source_visits'] for r in rows),
                odd_wait_exhausted=sum(r['odd_polls'] == 64 for r in rows),
                wrong_copy_diff=sum(r['wrong_copy'] != r['source'] for r in rows),
                bad=sum(r['bad'] for r in rows)))
    write('stage-summary.csv', list(summary[0]), summary)
    metrics = {
        'actual_nmis': len({r['nmi_id'] for r in nmi}),
        'step_comparisons': len(nmi), 'positive_bad': sum(r['bad'] for r in nmi + retry),
        'nmi_pending': sum(r['pending'] for r in nmi),
        'nmi_odd_wait_exhausted': sum(r['odd_polls'] == 64 for r in nmi if r['budget'] == 1),
        'nmi_wrong_copy_diff': sum(r['wrong_copy'] != r['source'] for r in nmi if r['budget'] == 1),
        'validation_cases': len(retry), 'validation_pending': sum(r['pending'] for r in retry),
        'parity_only_wrong_answer': sum(r['parity_only_answer'] != r['source'] for r in retry),
        'cursor_bytes': int(re.search(r'PX_LATCH_META,(\d+),', log).group(1)),
        'max_nmi_calls': max(r['calls'] for r in nmi),
        'max_validation_calls_after_cut': max(r['calls'] for r in retry),
        'max_nmi_source_visits': max(r['source_visits'] for r in nmi),
        'fresh_bpf_loads': 0, 'bpf_entry_executions': 0,
    }
    write('metrics.csv', ['metric', 'value'], [{'metric': k, 'value': v} for k, v in metrics.items()])
    wk = json.loads(read(out, 'wk-row.json.gz'))
    write('selected-wk.csv', ['function', 'id', 'instructions', 'load_instructions', 'rc',
          'verifier_message', 'own_body_verdict', 'cached', 'raw_run', 'loop_count', 'loop_depth'],
          [dict(function=wk['function'], id=wk['id'], instructions=wk['instructions'],
                load_instructions=wk['load_instructions'], rc=wk['rc'],
                verifier_message=wk['verifier_message'], own_body_verdict=wk['own_body_verdict'],
                cached=wk['verdict_cached'], raw_run='results/wk-20261011T002309Z/',
                loop_count=2, loop_depth=2)])
    write('environment.csv', ['property', 'value'], [
        {'property': 'native_guest', 'value': read(out, 'native/uname.gz').strip()},
        {'property': 'native_compiler', 'value': read(out, 'native-compiler.log.gz').splitlines()[1]},
        {'property': 'qemu', 'value': read(out, 'qemu-version.log.gz').splitlines()[1]},
        {'property': 'vcpus', 'value': 4}, {'property': 'memory_mib', 'value': 1024},
        {'property': 'nmi_cpus_observed', 'value': ';'.join(map(str, sorted({r['cpu'] for r in nmi})))},
        {'property': 'image', 'value': '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'},
        {'property': 'header_source', 'value': 'results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz'},
        {'property': 'insmod_rc', 'value': read(out, 'native/insmod.rc.gz').strip()},
        {'property': 'rmmod_rc', 'value': read(out, 'native/rmmod.rc.gz').strip()},
    ])
    failures = read(out, 'attempt-1-module-build.log.gz')
    final = read(out, 'module-build.log.gz')
    write('attempts.csv', ['attempt', 'kind', 'rc', 'guest_executed', 'detail', 'raw'], [
        {'attempt': 1, 'kind': 'host_module_build', 'rc': json.loads(failures.splitlines()[0])['rc'],
         'guest_executed': 0, 'detail': 'READ_ONCE-based RCU macro needs an lvalue; logging format lacked one unsigned field',
         'raw': 'attempt-1-module-build.log.gz'},
        {'attempt': 2, 'kind': 'host_module_build', 'rc': json.loads(final.splitlines()[0])['rc'],
         'guest_executed': 0, 'detail': 'Module built; missing MODULE_DESCRIPTION warning retained', 'raw': 'module-build.log.gz'},
        {'attempt': 2, 'kind': 'native_KVM_module', 'rc': 0, 'guest_executed': 1,
         'detail': '672 actual NMIs; 2016 step comparisons; 24 sequence-change controls; no positive failures',
         'raw': 'native/kernel.log.gz'}])
    print(json.dumps(metrics, indent=2))

if __name__ == '__main__':
    main()
