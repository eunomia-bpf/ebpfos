"""Normal-load verifier precision controls, using the AOT loader."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

from tools.aot.export import export_units, collect_verification


def package_crash(tree, output):
    """Trace the first recorded compiler crash without changing its products."""
    output.mkdir(parents=True, exist_ok=True)
    prepared = tree/'inputs/prepared'
    for row in csv.DictReader((prepared/'preparation-failed.csv').open()):
        path = prepared/row['id']/'package.pipeline-bug.json'
        if row['status'] != 'package_failed' or not path.exists():
            continue
        failure = json.loads(path.read_text())
        if failure.get('returncode') != -11:
            continue
        command = failure['command'][:-1] + ['/dev/null']
        debugger = ['gdb', '--batch', '-ex', 'set pagination off',
                    '-ex', 'set debuginfod enabled off', '-ex', 'run',
                    '-ex', 'thread apply all bt 20', '--args', *command]
        (output/'command.json').write_text(json.dumps(dict(input=str(path), command=debugger), indent=2)+'\n')
        with (output/'debugger.log').open('w') as log:
            subprocess.run(debugger, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
        print('Compiler crash trace: '+str(output/'debugger.log'), flush=True)
        return
    raise RuntimeError('retained preparation contains no compiler SIGSEGV receipt')


def run(tree, output, private_prototypes=False, source_invariants=False):
    output.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_suffix('.c')
    files, plan, commands = {}, [], []
    for case in range(26 if source_invariants else 20 if private_prototypes else 17):
        obj = output/f'case-{case}.o'
        entry = 'context_control_'+str(case)
        command = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE='+str(case),
                   '-Dcontext_control='+entry,
                   '-c', str(source), '-o', str(obj)]
        if source_invariants and case == 25:
            # A changed version takes its original's unchecked set by field
            # path. The original (case 26, same names) tests task->fs before
            # reading fs->users; this version reads it without the test, so
            # that field stays nullable.
            codegen = str(tree/'compiler/bpf-codegen')
            original, facts = output/'case-25-original.ll', output/'case-25-original.json'
            ir = output/f'case-{case}.ll'
            for variant, path in ((26, original), (case, ir)):
                step = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE='+str(variant),
                        '-Dcontext_control='+entry, '-c', str(source), '-emit-llvm', '-S', '-o', str(path)]
                commands.append(step)
                subprocess.run(step, check=True)
            for step in ([codegen, '--source-invariant-facts='+str(facts), str(original)],
                         [codegen, '--source-invariants', str(ir), '-o', str(output/'case-25-self.o')]):
                commands.append(step)
                subprocess.run(step, check=True)
            command = [codegen, '--source-invariants-from='+str(facts), str(ir), '-o', str(obj)]
        elif source_invariants and case >= 20 and case != 21:
            ir = output/f'case-{case}.ll'
            command = command[:-2] + ['-emit-llvm', '-S', '-o', str(ir)]
            commands.append(command)
            subprocess.run(command, check=True)
            command = [str(tree/'compiler/bpf-codegen'), '--source-invariants', str(ir), '-o', str(obj)]
        commands.append(command)
        subprocess.run(command, check=True)
        if source_invariants and case == 25:
            from tools.aot.elf import btf_types

            def unchecked(path):
                types = btf_types(path)
                roots = {index for index, item in types.items() if item['kind'] == 12 and item['name'] == 'fs_users'}
                return any(item['kind'] == 17 and item['target'] in roots and
                           item['name'].startswith('source:unchecked:') and
                           len(item['name'].split('|', 1)[1].split(',')) > 1 for item in types.values())
            if not unchecked(output/'case-25-self.o'):
                raise AssertionError('the version compiled as its own original lost its unchecked read')
            if unchecked(obj):
                raise AssertionError('a version promoted a read that its original tested')
        elif source_invariants and case >= 20 and case != 21:
            from tools.aot.elf import btf_types
            types = btf_types(obj)
            roots = {index for index, item in types.items() if item['kind'] == 12 and item['name'] == entry}
            if not any(item['kind'] == 17 and item['target'] in roots and
                       item['name'].startswith('source:unchecked:') for item in types.values()):
                raise AssertionError('production compiler omitted the source-use condition')
            if not any(item['kind'] == 17 and item['name'] == 'arg:nonnull' for item in types.values()):
                raise AssertionError('production compiler emitted no source-derived arg:nonnull')
            if case == 24:
                import re
                text = ir.read_text()
                body = text.split('define dso_local i32 @'+entry, 1)[1].split('\n}', 1)[0]
                debug_id = re.findall(r'load i32[^\n]*!dbg !(\d+)', body)[-1]
                line, column = map(int, re.search(r'!'+debug_id+r' = !DILocation\(line: (\d+), column: (\d+)', text).groups())
                coordinate = str((line << 10) | (column & 1023))
                contracts = [item['name'] for item in types.values() if item['kind'] == 17 and item['target'] in roots and item['name'].startswith('source:unchecked:')]
                if any(coordinate in group.split('|', 1)[1].split(',') for contract in contracts for group in contract.removeprefix('source:unchecked:').split(';')):
                    raise AssertionError('an explicitly guarded source read was marked unchecked')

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
    if source_invariants:
        expected += ['rejected', 'verified', 'rejected', 'verified', 'rejected', 'rejected', 'rejected', 'verified',
                     'rejected']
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
    if source_invariants:
        if rows[21]['first_error_class'] != 'pointer_provenance' or 'or_null' not in rows[21]['first_diagnostic']:
            raise AssertionError('unannotated field control lost its normal nullable barrier')
        if rows[22]['first_error_class'] != 'memory_bounds' or "invalid mem access 'scalar'" not in rows[23]['first_diagnostic']:
            raise AssertionError('source invariant weakened extent or scalar-address rules')
        if rows[25]['first_error_class'] != 'pointer_provenance' or 'or_null' not in rows[25]['first_diagnostic']:
            raise AssertionError("a version's unchecked read of a field its original tested verified")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--private-prototypes', action='store_true')
    parser.add_argument('--source-invariants', action='store_true')
    parser.add_argument('--package-crash', action='store_true')
    args = parser.parse_args()
    if args.package_crash:
        package_crash(args.tree.resolve(), args.output.resolve())
        return
    run(args.tree.resolve(), args.output.resolve(), args.private_prototypes, args.source_invariants)


if __name__ == '__main__':
    main()
