#!/usr/bin/env python3
"""ABI binding controls through the C++ native cut; host diagnostics only."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile


SOURCES = {
    'extension': '''
__attribute__((noinline)) signed char foo(signed char x) { return x + 7; }
__attribute__((noinline)) signed char root(signed char x) { return foo(x); }
''',
    'storage': '''
struct triple { long a, b, c; };
__attribute__((noinline)) long foo(struct triple x) { return x.a + x.b + x.c; }
__attribute__((noinline)) long root(struct triple x) { return foo(x); }
''',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--btf-versions', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker, splitter, versions, out = [path.resolve() for path in
                                      (args.linker, args.splitter, args.btf_versions, args.out)]
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append(' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'controls.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-import-abi-') as directory:
        work = Path(directory)
        for name, code in SOURCES.items():
            folder = work / name
            folder.mkdir()
            (folder / 'source.c').write_text(code)
            run('clang', '-O1', '-g', '-emit-llvm', '-c', folder / 'source.c', '-o', folder / 'source.bc')
            run('clang', '-O1', '-g', '-c', folder / 'source.c', '-o', folder / 'image.o')
            run('pahole', '-J', folder / 'image.o')
            run(versions, '--btf', folder / 'image.o', '--out', folder / 'types.json')
            types = json.loads((folder / 'types.json').read_text())
            manifest = {'components': [
                {'id': 'caller', 'member_functions': ['root'], 'exports': [],
                 'imports': [{'symbol': 'foo', 'btf': types['functions']['foo']}]},
                {'id': 'provider', 'member_functions': ['foo'],
                 'exports': [{'symbol': 'foo', 'btf': types['functions']['foo']}], 'imports': []}]}
            (folder / 'manifest.json').write_text(json.dumps(manifest))
            (folder / 'addresses').write_text('foo\t1000\n')
            (folder / 'native').write_text('foo\n')
            run(splitter, '--input', folder / 'source.bc', '--out', folder / 'cut', '--count', '2',
                '--cut-native-callees', '--native-addresses', folder / 'addresses',
                '--native-btf-functions', folder / 'native')
            rows = list(csv.DictReader((folder / 'cut/functions.tsv').open(), delimiter='\t'))
            root = next(row for row in rows if row['function'] == 'root')
            ir = run('llvm-dis', root['unit'], '-o', '-').stdout
            source_ir = run('llvm-dis', folder / 'source.bc', '-o', '-').stdout
            declaration = next(line for line in ir.splitlines() if line.startswith('declare ') and '@foo(' in line)
            command = [linker, '--manifest', folder / 'manifest.json', '--component', 'caller',
                       '--input', folder / 'unit.ll', '--out', folder / 'linked.bc',
                       '--graph', folder / 'calls.tsv', '--native-addresses', folder / 'addresses',
                       '--native-btf-functions', folder / 'native',
                       '--image-btf', folder / 'image.o']
            # Existing declarations and recreated declarations must both keep
            # the actual native call ABI. These are real compiler attributes.
            for variant, text in (('existing', ir), ('recreated', ir.replace(declaration, '')),
                                  ('named', source_ir)):
                (folder / 'unit.ll').write_text(text)
                run(*command)
                run('opt', '-passes=verify', folder / 'linked.bc', '-disable-output')
                linked = run('llvm-dis', folder / 'linked.bc', '-o', '-').stdout
                (out / (name + '-' + variant + '.ll')).write_text(linked)
                actual = next(line for line in linked.splitlines() if line.startswith('declare ') and '@foo(' in line)
                assert '!ebpfos.component.import' in actual
                if name == 'extension':
                    assert 'signext i8 @foo(' in actual and any(
                        token in actual for token in ('i8 signext', 'i8 noundef signext')), actual
                else:
                    assert 'byval(%struct.triple) align 8' in actual, actual
            if name == 'extension':
                mismatches = [('return', declaration.replace('signext i8 @foo', 'zeroext i8 @foo')),
                              ('argument', declaration.replace('i8 noundef signext', 'i8 noundef zeroext'))]
            else:
                mismatches = [('alignment', declaration.replace('align 8', 'align 16'))]
            for kind, changed in mismatches:
                assert changed != declaration, declaration
                (folder / 'unit.ll').write_text(ir.replace(declaration, changed))
                failure = run(*command, ok=False)
                assert failure.returncode and 'component cut import ABI mismatch: foo' in failure.stderr
                (out / (name + '-' + kind + '-refused.log')).write_text(failure.stderr)
            # Named imports undergo the same comparison, before any U cut.
            if name == 'extension':
                changed = source_ir.replace('tail call signext i8 @foo(', 'tail call zeroext i8 @foo(')
            else:
                call = next(line for line in source_ir.splitlines() if 'call ' in line and '@foo(' in line)
                changed = source_ir.replace(call, call.replace('align 8', 'align 16'))
            assert changed != source_ir
            (folder / 'unit.ll').write_text(changed)
            failure = run(*command, ok=False)
            assert failure.returncode and 'component import call ABI mismatch: foo' in failure.stderr
            (out / (name + '-named-refused.log')).write_text(failure.stderr)
        print('LK_IMPORT_ABI_HOST_PASS actual signed-char/byval calls; extension and storage alignment preserved; mismatches refused')


if __name__ == '__main__':
    main()
