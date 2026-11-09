"""Normal-load verifier precision controls, using the AOT loader."""
import argparse
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

from tools.aot.export import export_units, collect_verification


def run(tree, output, private_prototypes=False):
    output.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_suffix('.c')
    files, plan, commands = {}, [], []
    for case in range(20 if private_prototypes else 17):
        obj = output/f'case-{case}.o'
        entry = 'context_control_'+str(case)
        command = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE='+str(case),
                   '-Dcontext_control='+entry,
                   '-c', str(source), '-o', str(obj)]
        commands.append(command)
        subprocess.run(command, check=True)
        files[obj.name] = obj
        plan.append(f'{obj.name}\t{entry}\t{entry}\tauto\t-')
    (output/'build.json').write_text(json.dumps(commands, indent=2)+'\n')
    table = output/'image.tsv'
    table.write_text('\n'.join(plan)+'\n')
    files['image.tsv'] = table
    options = SimpleNamespace(run=output/'raw', reload_plan=None,
                              driver=tree/'inputs/exporter/image_export',
                              kernel_image=tree/'inputs/native.bzImage',
                              verify_only=True, private_prototypes=private_prototypes, load_jobs=1, memory_mib=2048,
                              cpus=4, timeout_seconds=600)
    options.run.mkdir()
    export_units(files, options)
    rows = collect_verification(options.run, output, files)
    expected = ['verified', 'verified', 'rejected', 'rejected',
                'verified', 'verified', 'verified', 'rejected',
                'verified', 'rejected', 'verified', 'rejected', 'verified', 'rejected',
                'verified', 'rejected', 'rejected']
    if private_prototypes:
        expected = ['prototype_pass' if status == 'verified' else status for status in expected]
        expected += ['rejected', 'prototype_pass', 'rejected']
    actual = [row['status'] for row in rows]
    (output/'receipt.json').write_text(json.dumps(dict(expected=expected, actual=actual), indent=2)+'\n')
    if actual != expected:
        raise AssertionError([(i, row['status'], row['first_diagnostic'])
                              for i, row in enumerate(rows)])
    if not all(rows[i]['caller_context_calls'] for i in (2, 7)):
        raise AssertionError('negative controls did not reach their caller-context bodies')
    if rows[15]['first_error_class'] != 'offset_bounds':
        raise AssertionError('array-range negative failed outside the offset proof')
    if 'or_null' not in rows[16]['first_diagnostic']:
        raise AssertionError('array element lost its nullable pointer result')
    if private_prototypes:
        from tools.aot.census_export import prototype_body_status
        obligations = ['conditionally_passed_copy_rejected', 'conditionally_passed', 'own_body_rejected']
        own = [prototype_body_status(row) for row in rows[17:]]
        if own != obligations or not all(row['prototype_functions'] for row in rows[17:]):
            raise AssertionError(dict(own=own, expected=obligations, rows=rows[17:]))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--private-prototypes', action='store_true')
    args = parser.parse_args()
    run(args.tree.resolve(), args.output.resolve(), args.private_prototypes)


if __name__ == '__main__':
    main()
