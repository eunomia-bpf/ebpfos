#!/usr/bin/env python3
"""LLVM byval copies survive aliasing, padding and separate-unit type checking."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, mismatch=False):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if mismatch:
            assert p.returncode and 'component unit source type mismatch' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    tables = {}
    fixture = (HERE.parent / 'idioms/fixtures/scalar_arg_packets.c').read_text()
    for name in ('good', 'bad'):
        source = a.out / (name + '.c')
        source.write_text('#define BYVAL_CONTROL\n' +
                          (fixture if name == 'good' else fixture.replace('u64 middle;', 'long long middle;')))
        native = a.out / (name + '-native.bc')
        run(name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', native])
        native_text = run(name + '-native-ir', ['llvm-dis-18', native, '-o', '-'])
        assert 'byval(%struct.byval_record)' in native_text
        run(name + '-clean', ['opt-18', '-mtriple=bpf', '-passes=forceattrs,verify',
                             *['-force-remove-attribute=' + function + ':' + attribute
                               for function in ('byval_copy', '__v_scalar_driver')
                               for attribute in ('target-cpu', 'target-features', 'tune-cpu')],
                             native, '-o', a.out / (name + '-source.bc')])
        # Early preparation retains the implicit source ABI and all code. Its
        # saved logical prototype supplies declaration scopes after extraction.
        prepared = a.out / (name + '-prepared')
        run(name + '-prepare', [a.units.resolve(), '--prepare', '--input',
                                a.out / (name + '-source.bc'), '--out', prepared])
        run(name + '-prepare-code', ['llvm-diff-18', a.out / (name + '-source.bc'), prepared / 'linked.bc'])
        prepared_text = run(name + '-prepared-ir', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
        assert 'byval(%struct.byval_record)' in prepared_text and 'ebpfos.source.value-abi' in prepared_text
        units = a.out / (name + '-units')
        run(name + '-extract', [a.units.resolve(), '--input', prepared / 'linked.bc', '--out', units])
        rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
        tables[name] = {}
        for row in rows:
            unit = units / (row['id'] + '.bc')
            fixed = units / (row['id'] + '-fixed.bc')
            run(name + '-' + row['function'] + '-lower', [*lower, unit, '-o', fixed])
            tables[name][row['function']] = fixed.resolve()
        declaration = run(name + '-declaration', ['llvm-dis-18', tables[name]['__v_scalar_driver'], '-o', '-'])
        assert 'declare !dbg' in declaration and 'ebpfos.source.value-abi' in declaration
        assert 'byval(' not in declaration
        fixed = a.out / (name + '-fixed.bc')
        run(name + '-lower', [*lower, prepared / 'linked.bc', '-o', fixed])
        run(name + '-repeat', [*lower, fixed, '-o', a.out / (name + '-twice.bc')])
        text = run(name + '-ir', ['llvm-dis-18', fixed, '-o', '-'])
        twice = run(name + '-twice-ir', ['llvm-dis-18', a.out / (name + '-twice.bc'), '-o', '-'])
        assert text.splitlines()[1:] == twice.splitlines()[1:]
        assert 'byval(' not in text and 'byval.copy = alloca %struct.byval_record, align 8' in text
        body = text.split('define dso_local i64 @byval_copy(', 1)[1].split('\n}', 1)[0]
        assert body.count('call i64 @__ebpfos_read_64_a1(') == 4
        assert body.rfind('call i64 @__ebpfos_read_64_a1(') < body.index('store volatile')
        assert body.count('load volatile') == 4 and body.count('store volatile') == 3
        assert 'i64 31' in body and 'arg:untrusted' in text
        # The same pass leaves native calls and their implicit copies intact.
        run(name + '-native-before', ['opt-18', '-passes=verify', native, '-o', a.out / (name + '-native-before.bc')])
        run(name + '-native-after', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                                    '-passes=ebpfos-abi-debug,verify', native, '-o', a.out / (name + '-native-after.bc')])
        assert (a.out / (name + '-native-before.bc')).read_bytes() == (a.out / (name + '-native-after.bc')).read_bytes()

    # Physical pointer parameters match; differing original by-value member
    # types must still reject a separately compiled replacement.
    (a.out / 'members').write_text('__v_scalar_driver\nbyval_copy\n')
    for name in ('good', 'bad'):
        table = a.out / (name + '-table.tsv')
        table.write_text('function\tunit\n__v_scalar_driver\t' + str(tables['good']['__v_scalar_driver']) +
                         '\nbyval_copy\t' + str(tables[name]['byval_copy']) + '\n')
        run(name + '-link', [a.linker.resolve(), '--units', table.resolve(),
                            '--members', (a.out / 'members').resolve(),
                            '--out', (a.out / (name + '-linked.bc')).resolve(),
                            '--graph', (a.out / (name + '-graph.tsv')).resolve()], mismatch=name == 'bad')

    # An escaping callable and an inconsistent source layout cannot have their
    # implicit copy ABI silently changed. Keep their original instructions.
    source_text = run('exclusion-source', ['llvm-dis-18', a.out / 'good-source.bc', '-o', '-'])
    for name, revised in (
        ('escape', source_text.replace('@__v_license =', '@escaped = global ptr @byval_copy\n@__v_license =')),
        ('size-mismatch', re.sub(r'(name: "byval_record"[^\n]*size: )256', r'\g<1>248', source_text))):
        path = a.out / (name + '.ll')
        path.write_text(revised)
        run(name + '-before', ['opt-18', '-passes=verify', path, '-o', a.out / (name + '-before.bc')])
        run(name + '-after', [*lower, path, '-o', a.out / (name + '-after.bc')])
        run(name + '-code', ['llvm-diff-18', a.out / (name + '-before.bc'), a.out / (name + '-after.bc')])
        text = run(name + '-ir', ['llvm-dis-18', a.out / (name + '-after.bc'), '-o', '-'])
        assert 'byval(%struct.byval_record)' in text and 'byval.copy' not in text

    summary = dict(copy_before_aliased_writes=True, complete_32_byte_copy=True,
                   private_volatile_accesses_retained=True, idempotent=True,
                   source_record_types_retained_across_units=True,
                   linker_refuses_different_members=True, native_unchanged=True,
                   unresolved_uses_and_size_mismatches_unchanged=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
