#!/usr/bin/env python3
"""Extract KVM metadata transport results; give no source execution credit."""
import argparse, csv, errno, gzip, hashlib, json
from pathlib import Path

def read(path):
    return gzip.decompress(path.read_bytes()).decode()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['raw', 'selection', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    def table(name, rows):
        with (a.out / name).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    controls = []; workloads = []; outputs = []
    for arm, folder in [('baseline', 'baseline-control'), ('updated', 'native-control-02')]:
        guest = a.raw / folder / 'native'
        command = json.loads(read(a.raw / folder / 'native-command.json.gz'))
        clocks = [read(guest / (n + '.gz')).strip() for n in ['clock-before', 'clock-after']]
        assert clocks == ['tsc', 'tsc']
        assert read(guest / 'workload.rc.gz').strip() == '0'
        output = read(guest / 'workload.log.gz'); outputs.append(output)
        workloads.append(dict(arm=arm, workload_rc=0, clock_before=clocks[0], clock_after=clocks[1],
            output_sha256=hashlib.sha256(output.encode()).hexdigest(), image_sha256=command['image_sha256'],
            compiled_functions_executed=0))
        rows = list(csv.DictReader(read(guest / 'transport.csv.gz').splitlines()))
        assert len(rows) == 12
        for row in rows:
            count = int(row['records']); expected = int(row['expected_errno'])
            if arm == 'baseline' and count > 256 and row['control'] != 'ordinary_program':
                expected = errno.E2BIG
            observed = int(row['observed_errno'])
            assert observed == expected, (arm, row)
            assert row['executed'] == '0'
            controls.append(dict(arm=arm, control=row['control'], records=count,
                expected_kernel_errno=expected, observed_kernel_errno=observed, passed=1, executed=0))
        # The same binary expects the repaired interface. The old image
        # intentionally exits1; interpret its raw errno against the old cap.
        assert read(guest / 'controls.rc.gz').strip() == ('1' if arm == 'baseline' else '0')
    assert outputs[0] == outputs[1]
    table('transport.csv', controls); table('native.csv', workloads)
    layouts = list(csv.DictReader(read(a.raw / 'field-controls.csv.gz').splitlines()))
    assert len(layouts) == 13 and all(row['passed'] == '1' for row in layouts)
    table('layout-controls.csv', layouts)
    assertions = json.loads(read(a.raw / 'field-layout-assertions.json.gz'))
    assert assertions['same_image_exact'] and not assertions['partial_table_created']
    assert assertions['same_image_records'] == 842 and assertions['changed_root_layout_refused']
    table('storage-layout.csv', [dict(storage='__percpu_layout', baseline_bytes=159104,
        updated_bytes=159040, authority_relocation='refused', partial_table_created=0)])
    selected = json.loads(read(a.selection)); assert len(selected) == 135
    table('functions.csv', [dict(function=row['function'], source_id=row['id'],
        whole_set_loaded=0, functions_active_together=0, differential='not_run',
        native_tsc_median='', compiled_tsc_median='', native_tsc_p99='', compiled_tsc_p99='',
        cost_established=0, status='needs_source_reemission_for_execution_image') for row in selected])
    counts = dict(selected_originals=135, complete_source_write_records=842,
        metadata_bytes=842*16, old_transport_record_limit=256,
        updated_transport_controls_passed=12, baseline_transport_controls_explained=12,
        storage_layout_controls_passed=13, whole_set_loaded=0, functions_active_together=0,
        compiled_differentials_run=0, compiled_differential_failures_observed=0,
        functions_with_per_call_cost=0, native_busybox_rc=0, native_workload_outputs_equal=1)
    table('counts.csv', [dict(metric=k, value=v) for k,v in counts.items()])
    print(json.dumps(counts))

if __name__ == '__main__': main()
