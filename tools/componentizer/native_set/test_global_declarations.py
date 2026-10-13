#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Retain source extern descriptions without importing storage or granting access."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def run(argv, env=None):
    result = subprocess.run(list(map(str, argv)), env=env, capture_output=True, text=True, timeout=90)
    assert not result.returncode, result.stdout + result.stderr
    return result.stdout


def normalized(text):
    return '\n'.join(line for line in text.splitlines() if not line.startswith('; ModuleID ='))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    args = parser.parse_args()
    record = 'struct record { unsigned flag, words[2]; unsigned ready:1; };'
    cases = [
        ('scalar', record, 'return state.flag;', [], True, True),
        ('unread_bitfield', record, 'return state.words[1];', [], True, True),
        ('bitfield_read', record, 'return state.ready;', [], True, False),
        ('writer', record, 'state.flag=index; return state.flag;', [], True, False),
        ('escape', record, 'sink(&state); return state.flag;', [], True, False),
        ('dynamic', record, 'return state.words[index];', [], True, False),
        ('wrong_member', record.replace('words', 'other'), 'return state.flag;', [], False, False),
        ('wrong_bitfield', record.replace('ready:1', 'ready:2'), 'return state.flag;', [], False, False),
        ('wrong_storage', record.replace('words[2]', 'words[3]'), 'return state.flag;', [], False, False),
        ('missing_source_type', record, 'return state.flag;', ['-feliminate-unused-debug-types'], False, False),
        ('freed_init', record, 'return init_state.flag;', [], False, False),
        ('missing_image_var', record, 'return missing.flag;', [], False, False),
    ]
    with tempfile.TemporaryDirectory(prefix='native-global-declarations-') as temp:
        work = Path(temp)
        (work/'image.c').write_text(record+'\nstruct record state;\nstruct record init_state __attribute__((section(".init.data")));\nint main(void) {return 0;}\n')
        run(['clang-18', '-g', '-O0', '-fno-pie', '-no-pie', work/'image.c', '-o', work/'image'])
        run([args.pahole.resolve(), '-J', '--btf_features=var,global_var',
             work/'image'])
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work/'image')}
        for label, declaration, body, flags, described, imported in cases:
            before, after, bound = [work/(label+suffix) for suffix in ('.bc', '-after.bc', '-bound.bc')]
            source = work/(label+'.c')
            source.write_text(declaration+'\nextern struct record state, init_state, missing;\nextern void sink(void *);\nunsigned read_value(unsigned index) {'+body+'}\n')
            run(['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types', *flags,
                 '-emit-llvm', '-c', source, '-o', before])
            plugin = '-load-pass-plugin='+str(args.plugin.resolve())
            run(['opt-18', plugin, '-passes=ebpfos-native-global-declarations,verify', before, '-o', after], env)
            original = run(['llvm-dis-18', before, '-o', '-'])
            transformed = run(['llvm-dis-18', after, '-o', '-'])
            symbol = next(line for line in transformed.splitlines() if line.startswith('@') and 'external ' in line)
            assert ('!dbg' in symbol) == described, (label, symbol)
            assert 'section ".ksyms"' not in symbol, label
            run(['llvm-diff-18', before, after])
            if not described:
                assert normalized(original) == normalized(transformed), label
            again = work/(label+'-again.bc')
            run(['opt-18', plugin, '-passes=ebpfos-native-global-declarations,verify', after, '-o', again], env)
            assert normalized(transformed) == normalized(run(['llvm-dis-18', again, '-o', '-'])), label
            run(['opt-18', plugin, '-passes=ebpfos-native-global-reads,verify', after, '-o', bound], env)
            output = run(['llvm-dis-18', bound, '-o', '-'])
            symbol = next(line for line in output.splitlines() if line.startswith('@') and 'external ' in line)
            assert ('section ".ksyms"' in symbol) == imported, (label, symbol)
            print(label+' PASS')
        # Two complete source records with the same spelling but conflicting
        # members must not be selected by the order of debug metadata.
        (work/'conflict.c').write_text('struct record {unsigned renamed, words[2]; unsigned ready:1;};\nstruct record conflict;\n')
        run(['clang-18', '-g', '-O1', '-emit-llvm', '-c', work/'conflict.c', '-o', work/'conflict.bc'])
        run(['llvm-link-18', work/'scalar.bc', work/'conflict.bc', '-o', work/'ambiguous.bc'])
        run(['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-native-global-declarations,verify', work/'ambiguous.bc', '-o', work/'ambiguous-after.bc'], env)
        text = run(['llvm-dis-18', work/'ambiguous-after.bc', '-o', '-'])
        assert '!dbg' not in next(line for line in text.splitlines() if line.startswith('@state =')), text[:1000]
        print('conflicting_source_records PASS')


if __name__ == '__main__':
    main()
