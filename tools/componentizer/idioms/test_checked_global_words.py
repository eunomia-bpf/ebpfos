#!/usr/bin/env python3
"""Check memory effects, escaping addresses and valid-index equivalence."""
import argparse
import ctypes
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(argv=argv, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands))
        result.check_returncode()
        return result.stdout

    cases = [('load', 8, True, 'i64 %index', 'load volatile i64, ptr %p', 1),
             ('store', 8, True, 'i64 %index', 'store volatile i64 9, ptr %p', 1),
             ('larger', 16, True, 'i64 %index', 'load i64, ptr %p', 0),
             ('private', 8, False, 'i64 %index', 'load i64, ptr %p', 0),
             ('constant', 8, True, 'i64 0', 'load i64, ptr %p', 0),
             ('atomic', 8, True, 'i64 %index', 'load atomic i64, ptr %p seq_cst, align 8', 0),
             ('escape', 8, True, 'i64 %index', 'load i64, ptr %p', 0),
             ('early', 8, True, 'i64 %index', 'load volatile i64, ptr %p', 1)]
    for name, size, ksym, index, access, expected in cases:
        source = '@g = external global ' + ('i64' if size == 8 else '[2 x i64]')
        source += ', section ".ksyms"\n' if ksym else '\n'
        source += 'declare void @escape(ptr)\ndefine i64 @worker(i64 %index, i1 %skip) {\n'
        source += '%p = getelementptr i64, ptr @g, ' + index + '\n'
        if name == 'early':
            source += 'br i1 %skip, label %exit, label %read\nread:\n'
        if name == 'escape':
            source += 'call void @escape(ptr %p)\n'
        source += ('' if name == 'store' else '%value = ') + access + '\n'
        source += 'ret i64 ' + ('9' if name == 'store' else '%value') + '\n'
        if name == 'early':
            source += 'exit:\nret i64 7\n'
        source += '}\n'
        original, after = a.out / (name + '.ll'), a.out / (name + '-after.ll')
        original.write_text(source)
        command = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                   '-passes=ebpfos-checked-global-words,verify']
        report = json.loads(run(name, [*command, original, '-S', '-o', after]))
        assert report['word_checks'] == expected
        text = after.read_text()
        if expected:
            assert 'ret i64 -34' in text
            assert 'getelementptr i64, ptr @g, i64 %index' not in text
            assert text.count('volatile') == source.count('volatile')
            if name == 'early':
                assert text.index('br i1 %skip') < text.index('global.word.outside')
        repeated = a.out / (name + '-repeat.bc')
        assert json.loads(run(name + '-repeat', [*command, after, '-o', repeated]))['word_checks'] == 0
        run(name + '-unchanged', ['llvm-diff-18', after, repeated])

    for name, address in [('no-indices', '%p = getelementptr i64, ptr @g\n'),
                          ('vector', '%v = getelementptr i64, ptr @g, <2 x i64> <i64 0, i64 1>\n'
                                     '%p = extractelement <2 x ptr> %v, i32 0\n')]:
        source = '@g = external global i64, section ".ksyms"\n'
        source += 'define i64 @worker() {\n' + address + '%v0 = load i64, ptr %p\nret i64 %v0\n}\n'
        path = a.out / (name + '.ll')
        path.write_text(source)
        assert json.loads(run(name, [*command, path, '-disable-output']))['word_checks'] == 0

    path = a.out / 'padded-word.ll'
    path.write_text('target datalayout = "e-p:64:64-i64:128"\n'
                    '@g = external global [8 x i8], section ".ksyms"\n'
                    'define i64 @worker(i64 %index) {\n'
                    '%p = getelementptr i64, ptr @g, i64 %index\n'
                    '%v = load i64, ptr %p\nret i64 %v\n}\n')
    assert json.loads(run('padded-word', [*command, path, '-disable-output']))['word_checks'] == 0

    # All defined original inputs use index zero. Compare actual volatile
    # reads/writes there, and exercise the guarded error without invoking UB
    # in the original. This is a host compiler diagnostic, not KVM evidence.
    (a.out / 'data.c').write_text('unsigned long g;\n')
    for form in ['load', 'load-after', 'store', 'store-after']:
        run(form + '-native', ['clang-18', '-shared', '-fPIC', a.out / (form + '.ll'),
                              a.out / 'data.c', '-o', a.out / (form + '.so')])
    libraries = {name: ctypes.CDLL(str((a.out / (name + '.so')).resolve()))
                 for name in ['load', 'load-after', 'store', 'store-after']}
    for lib in libraries.values():
        lib.worker.argtypes = [ctypes.c_ulong, ctypes.c_bool]
        lib.worker.restype = ctypes.c_ulong
    for value in [0, 1, 2**31 - 1, 2**32, 2**63, 2**64 - 1]:
        for index in [0, 2**61, 2**62, 2**63, 2**63 + 2**61]:
            for lib in libraries.values():
                ctypes.c_ulong.in_dll(lib, 'g').value = value
            assert libraries['load'].worker(index, False) == libraries['load-after'].worker(index, False) == value
            assert libraries['store'].worker(index, False) == libraries['store-after'].worker(index, False) == 9
            for name in ['store', 'store-after']:
                assert ctypes.c_ulong.in_dll(libraries[name], 'g').value == 9
    for name in ['load-after', 'store-after']:
        for index in [1, 2**32 - 1, 2**64 - 1]:
            lib = libraries[name]
            ctypes.c_ulong.in_dll(lib, 'g').value = 123
            assert lib.worker(index, False) == (2**64 - 34)
            assert ctypes.c_ulong.in_dll(lib, 'g').value == 123
    print(json.dumps(dict(controls=len(cases) + 3, valid_pairs=60, error_checks=6, repeated_insertions=0,
                          kvm_run=False)))


if __name__ == '__main__':
    main()
