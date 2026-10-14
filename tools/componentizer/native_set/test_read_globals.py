#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check scalar global bindings without granting writer or pointer authority."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def run(argv, env=None):
    p = subprocess.run(list(map(str, argv)), env=env, capture_output=True, text=True)
    assert not p.returncode, p.stdout + p.stderr
    return p.stdout


def normalized(text):
    return '\n'.join(x for x in text.splitlines() if not x.startswith('; ModuleID ='))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    args = parser.parse_args()
    declaration = '''struct record { unsigned flag, words[2]; void (*callback)(int); unsigned short tail; };
struct record state;
enum phase { OFF, ON }; enum phase phase;
volatile unsigned long ticks;
unsigned init_state __attribute__((section(".init.data")));
unsigned missing;
union view { unsigned long word; void *pointer; }; union view mixed;
union numbers { unsigned long word; unsigned pair[2]; }; union numbers numeric;
struct flags { unsigned bit:1; }; struct flags flags;
'''
    cases = [
        ('scalar_field', 'return state.flag;', '', True, 'state'),
        ('fixed_array', 'return state.words[1];', '', True, 'state'),
        ('complete_array_pair', 'return *(unsigned long *)state.words;', '', True, 'state'),
        ('enum', 'return phase;', '', True, 'phase'),
        ('volatile', 'return ticks;', '', True, 'ticks'),
        ('unread_callback_prototype', 'return state.flag;', 'callback_proto', True, 'state'),
        ('partial_integer', 'return *(unsigned char *)&state.flag;', '', False, 'state'),
        ('pointer_cell', 'return (unsigned long)state.callback;', '', False, 'state'),
        ('writer', 'state.flag = index; return state.flag;', '', False, 'state'),
        ('escape', 'sink(&state); return state.flag;', '', False, 'state'),
        ('dynamic_array', 'return state.words[index];', '', False, 'state'),
        ('atomic', 'return __atomic_load_n(&state.flag, __ATOMIC_RELAXED);', '', False, 'state'),
        ('member_name_mismatch', 'return state.flag;', 'member_name', False, 'state'),
        ('member_width_mismatch', 'return state.flag;', 'member_width', False, 'state'),
        ('missing_var', 'return missing;', '', False, 'missing'),
        ('freed_init_storage', 'return init_state;', '', False, 'init_state'),
        ('numeric_union_views', 'return numeric.word;', '', True, 'numeric'),
        ('pointer_union_view', 'return mixed.word;', '', False, 'mixed'),
        ('bitfield_cell', 'return flags.bit;', '', False, 'flags'),
        ('real_definition', 'return state.flag;', 'definition', False, 'state'),
        ('callback_presence_eq', 'return state.callback == 0;', '', True, 'state'),
        ('callback_presence_ne', 'return state.callback != 0;', '', True, 'state'),
        ('callback_presence_unread_proto', 'return state.callback == 0;', 'callback_proto', True, 'state'),
        ('callback_nonnull_comparison', 'return state.callback == target;', '', False, 'state'),
        ('callback_call', 'if(state.callback) state.callback(1); return 0;', '', False, 'state'),
        ('callback_escape', 'sink((void *)state.callback); return 0;', '', False, 'state'),
        ('callback_bits', 'return (unsigned long)state.callback;', '', False, 'state'),
        ('callback_atomic_presence', 'return __atomic_load_n(&state.callback, __ATOMIC_RELAXED) == 0;', '', False, 'state'),
        ('callback_presence_bad_member', 'return state.callback == 0;', 'member_name', False, 'state'),
        ('callback_presence_bad_extent', 'return state.callback == 0;', 'member_width', False, 'state'),
        ('pointer_union_presence', 'return mixed.pointer == 0;', '', False, 'mixed'),
    ]
    with tempfile.TemporaryDirectory(prefix='native-global-reads-') as temp:
        work = Path(temp)
        (work / 'image.c').write_text(declaration.replace('unsigned missing;\n', '') + 'int main(void) { return 0; }\n')
        run(['clang-18', '-g', '-O0', '-fno-pie', '-no-pie', work / 'image.c', '-o', work / 'image'])
        run([args.pahole.absolute(), '-J', '--btf_features=var,global_var',
             '--btf_encode_detached=' + str(work / 'image.btf'), work / 'image'])
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work / 'image.btf')}
        for label, body, change, accepted, name in cases:
            data = declaration
            if change == 'callback_proto':
                data = data.replace('(*callback)(int)', '(*callback)(unsigned long)')
            if change == 'member_name':
                data = data.replace('words[2]', 'other[2]')
            if change == 'member_width':
                data = data.replace('unsigned flag, words[2]', 'unsigned long flag; unsigned words[2]')
            source, full, before, after = [work / (label + suffix) for suffix in ('.c', '-full.bc', '.bc', '-after.bc')]
            source.write_text(data + '\nextern void sink(void *); extern void target(int);\nunsigned long read_value(unsigned index) { ' + body + ' }\n')
            run(['clang-18', '-g', '-O1', '-emit-llvm', '-c', source, '-o', full])
            if change == 'definition':
                before = full
            else:
                run(['llvm-extract-18', '--func=read_value', full, '-o', before])
            pipeline = ['opt-18', '-load-pass-plugin=' + str(args.plugin.absolute()),
                        '-passes=ebpfos-native-global-reads,verify']
            run([*pipeline, before, '-o', after], env)
            original = run(['llvm-dis-18', before, '-o', '-'])
            transformed = run(['llvm-dis-18', after, '-o', '-'])
            symbol = next(x for x in transformed.splitlines() if x.startswith('@' + name + ' ='))
            assert ('section ".ksyms"' in symbol) == accepted, (label, symbol)
            if accepted:
                old = next(x for x in original.splitlines() if x.startswith('@' + name + ' ='))
                assert (' constant ' in old) == (' constant ' in symbol), label
                run(['llvm-diff-18', before, after])
                again = work / (label + '-again.bc')
                run([*pipeline, after, '-o', again], env)
                assert normalized(transformed) == normalized(run(['llvm-dis-18', again, '-o', '-'])), label
            else:
                assert normalized(original) == normalized(transformed), label
            print(label + ' PASS')


if __name__ == '__main__':
    main()
