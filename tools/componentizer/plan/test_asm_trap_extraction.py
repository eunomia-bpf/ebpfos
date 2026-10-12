#!/usr/bin/env python3
"""Keep hardware-event dependencies with emitted operations across extraction."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'units', 'reader', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--file-before', type=Path, required=True)
    parser.add_argument('--file-after', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == 0, (label, result.stderr.decode(errors='replace'))
        return result.stdout

    source = '''target triple="x86_64-pc-linux-gnu"
define void @trap() {
 call void asm sideeffect "ud2", "~{dirflag},~{fpsr},~{flags}"()
 unreachable
}
define void @plain() { ret void }
define i64 @dead_site() {
 br i1 false, label %bad, label %done
bad:
 call void asm sideeffect "ud2", "~{dirflag},~{fpsr},~{flags}"()
 unreachable
done:
 ret i64 42
}
!ebpfos.koperation.bindings=!{!0}
!0=!{!"ud2_terminal",i32 101}
'''
    (out / 'source.ll').write_text(source)
    (out / 'trap.S').write_text('''.text
.globl trap
.type trap,@function
trap:
 ud2
.size trap,.-trap
''')
    (out / 'file-source.ll').write_text('''target triple="x86_64-pc-linux-gnu"
declare void @trap() noreturn
define void @plain() { ret void }
!ebpfos.koperation.bindings=!{!0}
!0=!{!"ud2_terminal",i32 101}
''')
    (out / 'names').write_text('trap\n')
    run('file-assemble', ['llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj',
        out / 'trap.S', '-o', out / 'trap-native.o'])
    rows = []
    for arm in ('before', 'after'):
        work = out / arm; work.mkdir(exist_ok=True)
        lowered = work / 'lowered.bc'
        run(arm + '-lower', ['opt-18', '-load-pass-plugin=' + str(getattr(args, arm).resolve()),
            '-passes=p-x86-lower,verify', out / 'source.ll', '-o', lowered])
        run(arm + '-extract', [args.units.resolve(), '--input', lowered,
            '--out', work / 'units', '--select-function=trap,plain,dead_site'])
        with (work / 'units/functions-0.tsv').open() as stream:
            inventory = list(csv.DictReader(stream, delimiter='\t'))
        objects = []
        for item in inventory:
            name = item['function']; obj = work / (name + '.o')
            optimized = work / (name + '.bc')
            run(arm + '-' + name + '-opt', ['opt-18', '-passes=default<O2>,verify',
                work / 'units' / (item['id'] + '.bc'), '-o', optimized])
            run(arm + '-' + name + '-codegen', ['llc-18', '-mcpu=v3', '-filetype=obj',
                optimized, '-o', obj])
            run(arm + '-' + name + '-text', ['llvm-objcopy-18',
                '--dump-section=.text=' + str(work / (name + '.text')), obj])
            objects.append((item['id'], name, obj))
        # Also cover a module-level dead trap: retaining a constant globally
        # must not introduce an event dependency after its operation dies.
        dead_ir = source[source.index('define i64 @dead_site'):]
        (work / 'dead-only.ll').write_text('target triple="x86_64-pc-linux-gnu"\n' + dead_ir)
        run(arm + '-dead-only-lower', ['opt-18',
            '-load-pass-plugin=' + str(getattr(args, arm).resolve()),
            '-passes=p-x86-lower,default<O2>,verify', work / 'dead-only.ll',
            '-o', work / 'dead-only.bc'])
        run(arm + '-dead-only-codegen', ['llc-18', '-mcpu=v3', '-filetype=obj',
            work / 'dead-only.bc', '-o', work / 'dead-only.o'])
        run(arm + '-dead-only-text', ['llvm-objcopy-18',
            '--dump-section=.text=' + str(work / 'dead-only.text'), work / 'dead-only.o'])
        objects.append(('99', 'dead-only', work / 'dead-only.o'))
        (work / 'objects.tsv').write_text(''.join(f'{i}\t{p}\n' for i, _, p in objects))
        run(arm + '-dependencies', [args.reader.resolve(), work / 'objects.tsv', work / 'calls.tsv'])
        with (work / 'calls.tsv').open() as stream:
            observed = {r['id']: r['callees'] for r in csv.DictReader(stream, delimiter='\t')}
        for index, name, _ in objects:
            targets = observed[index].split(',') if observed[index] else []
            expected = ['asm_exc_invalid_op', 'exc_invalid_op'] if (
                arm == 'after' and name == 'trap') or (
                arm == 'before' and name == 'dead-only') else []
            assert targets == expected, (arm, name, targets, expected)
            rows.append(dict(arm=arm, function=name, dependencies=targets))
        run(arm + '-file-lift', [getattr(args, 'file_' + arm).resolve(),
            out / 'file-source.ll', out / 'trap-native.o', out / 'names',
            work / 'file-source.bc', work / 'file-report.json', '--no-inline'])
        run(arm + '-file-lower', ['opt-18',
            '-load-pass-plugin=' + str(getattr(args, arm).resolve()),
            '-passes=p-x86-lower,verify', work / 'file-source.bc', '-o', work / 'file.bc'])
        run(arm + '-file-extract', [args.units.resolve(), '--input', work / 'file.bc',
            '--out', work / 'file-units', '--select-function=trap'])
        with (work / 'file-units/functions-0.tsv').open() as stream:
            item, = list(csv.DictReader(stream, delimiter='\t'))
        run(arm + '-file-codegen', ['llc-18', '-mcpu=v3', '-filetype=obj',
            work / 'file-units' / (item['id'] + '.bc'), '-o', work / 'file-trap.o'])
        run(arm + '-file-text', ['llvm-objcopy-18',
            '--dump-section=.text=' + str(work / 'file-trap.text'), work / 'file-trap.o'])
        (work / 'file-objects.tsv').write_text(f"{item['id']}\t{work / 'file-trap.o'}\n")
        run(arm + '-file-dependencies', [args.reader.resolve(), work / 'file-objects.tsv',
            work / 'file-calls.tsv'])
        with (work / 'file-calls.tsv').open() as stream:
            row, = list(csv.DictReader(stream, delimiter='\t'))
        targets = row['callees'].split(',') if row['callees'] else []
        assert targets == (['asm_exc_invalid_op', 'exc_invalid_op'] if arm == 'after' else []), row
        rows.append(dict(arm=arm, function='file-trap', dependencies=targets))
    for name in ('trap', 'plain', 'dead_site', 'dead-only', 'file-trap'):
        assert (out / 'before' / (name + '.text')).read_bytes() == (
            out / 'after' / (name + '.text')).read_bytes(), name
    (out / 'rows.json').write_text(json.dumps(rows, indent=2) + '\n')
    print('PASS trap extraction, plain/dead exclusions and identical BPF instruction bytes; host only')


if __name__ == '__main__':
    main()
