"""Normal-load verifier precision controls, using the AOT loader."""
import argparse
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

from tools.aot.export import export_units, collect_verification


def run(tree, output):
    output.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_suffix('.c')
    files, plan, commands = {}, [], []
    for case in range(21):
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
                              verify_only=True, load_jobs=1, memory_mib=2048,
                              cpus=4, timeout_seconds=600)
    options.run.mkdir()
    export_units(files, options)
    rows = collect_verification(options.run, output, files)
    expected = ['verified', 'verified', 'rejected', 'rejected',
                'verified', 'verified', 'verified', 'rejected',
                'verified', 'rejected', 'verified', 'rejected', 'verified', 'rejected',
                'verified', 'rejected', 'rejected',
                'verified', 'rejected', 'verified', 'rejected']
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
    if not all("invalid mem access 'scalar'" in rows[i]['first_diagnostic']
               for i in (18, 20)):
        raise AssertionError('shifted address bits retained a pointer capability')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.tree.resolve(), args.output.resolve())


if __name__ == '__main__':
    main()
