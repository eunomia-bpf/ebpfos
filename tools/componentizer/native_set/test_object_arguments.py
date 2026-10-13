#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host controls for original global addresses at checked native boundaries."""
import argparse
import os
from pathlib import Path
import re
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
    declarations = '''
struct record { unsigned long value; unsigned flags:1; };
struct other { unsigned long value; unsigned flags:1; };
struct record state, peer;
const struct record constant;
struct record init_state __attribute__((section(".init.data")));
struct record cpu_state __attribute__((section(".data..percpu")));
struct record missing;
'''
    signatures = '''
unsigned long native_read(struct record *p);
unsigned long native_const(const struct record *p);
unsigned long native_other(struct other *p);
unsigned long native_field(unsigned long *p);
unsigned long native_void(void *p);
unsigned long native_user(struct record __attribute__((btf_type_tag("user"))) *p);
'''
    bodies = '''
unsigned long native_read(struct record *p) { return p->value; }
unsigned long native_const(const struct record *p) { return p->value; }
unsigned long native_other(struct other *p) { return p->value; }
unsigned long native_field(unsigned long *p) { return *p; }
unsigned long native_void(void *p) { return 0; }
unsigned long native_user(struct record __attribute__((btf_type_tag("user"))) *p) { return 0; }
int main(void) { return 0; }
'''
    cases = [
        ('whole_object', 'return native_read(&state);', '', True, 'state'),
        ('constant_object', 'return native_const(&constant);', '', True, 'constant'),
        ('aliased_metadata', 'return native_read(&state);', 'alias_metadata', True, 'state'),
        ('repeated_calls', 'return native_read(&state) + native_read(&state);', '', True, 'state'),
        ('unknown_call', 'return ordinary(&state);', '', False, 'state'),
        ('other_pointee', 'return native_other((struct other *)&state);', '', False, 'state'),
        ('opaque_pointee', 'return native_void(&state);', '', False, 'state'),
        ('user_address', 'return native_user(&state);', '', False, 'state'),
        ('field_address', 'return native_field(&state.value);', '', False, 'state'),
        ('offset_address', 'return native_read(&state + 1);', '', False, 'state'),
        ('mixed_read', 'return native_read(&state) + state.value;', '', False, 'state'),
        ('mixed_write', 'state.value = index; return native_read(&state);', '', False, 'state'),
        ('pointer_store', 'escaped = &state; return native_read(&state);', '', False, 'state'),
        ('pointer_return', 'native_read(&state); return (unsigned long)&state;', '', False, 'state'),
        ('selected_pointer', 'return native_read(index ? &state : &peer);', '', False, 'state'),
        ('init_storage', 'return native_read(&init_state);', '', False, 'init_state'),
        ('percpu_storage', 'return native_read(&cpu_state);', '', False, 'cpu_state'),
        ('missing_var', 'return native_read(&missing);', '', False, 'missing'),
        ('source_member_name', 'return native_read(&state);', 'member_name', False, 'state'),
        ('source_signedness', 'return native_read(&state);', 'signedness', False, 'state'),
        ('source_extent', 'return native_read(&state);', 'extent', False, 'state'),
        ('stale_function', 'return native_read(&state);', 'function', False, 'state'),
        ('stale_prototype', 'return native_read(&state);', 'prototype', False, 'state'),
        ('missing_call_contract', 'return native_read(&state);', 'call_metadata', False, 'state'),
        ('no_debug', 'return native_read(&state);', 'no_debug', False, 'state'),
    ]
    with tempfile.TemporaryDirectory(prefix='native-object-arguments-') as temp:
        work = Path(temp)
        (work / 'image.c').write_text(declarations.replace('struct record missing;', '') + bodies)
        run(['clang-18', '-g', '-O0', '-fno-pie', '-no-pie', work / 'image.c', '-o', work / 'image'])
        run([args.pahole.absolute(), '-J', '--btf_features=var,global_var,type_tag',
             '--btf_encode_detached=' + str(work / 'image.btf'), work / 'image'])
        names = re.findall(r'unsigned long (native_\w+)\(', signatures)
        (work / 'native.def').write_text(''.join('NATIVE_FUNCTION(' + n + ', ' + n + ', KF_DESTRUCTIVE)\n' for n in names))
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work / 'image.btf'),
               'EBPFOS_NATIVE_SET': str(work / 'native.def')}
        pipeline = ['opt-18', '-load-pass-plugin=' + str(args.plugin.absolute())]
        for label, body, change, accepted, symbol in cases:
            data = declarations
            if change == 'member_name':
                data = data.replace('value; unsigned flags', 'renamed; unsigned flags')
            if change == 'signedness':
                data = data.replace('unsigned long value;', 'signed long value;')
            if change == 'extent':
                data = data.replace('unsigned flags:1;', 'unsigned flags:1; unsigned long extra;')
            source, full, selected, before, after = [work / (label + s) for s in ('.c', '-full.bc', '.bc', '-bound.bc', '-after.bc')]
            source.write_text(data + signatures + '\nextern unsigned long ordinary(struct record *);\n'
                              'extern struct record *escaped;\nunsigned long caller(unsigned index) { ' + body + ' }\n')
            run(['clang-18', '-g0' if change == 'no_debug' else '-g', '-O1', '-emit-llvm', '-c', source, '-o', full])
            run(['llvm-extract-18', '--func=caller', full, '-o', selected])
            run([*pipeline, '-passes=ebpfos-native-set,verify', selected, '-o', before], env)
            if change in ('function', 'prototype', 'call_metadata', 'alias_metadata'):
                text = run(['llvm-dis-18', before, '-o', '-'])
                if change == 'alias_metadata':
                    declaration = re.search(r'(!\d+ = !\{)!"native_read", !"native_read", i32 \d+, i32 \d+\}', text)
                    assert declaration, label
                    next_id = max(map(int, re.findall(r'^!(\d+) =', text, re.M))) + 1
                    alias = declaration.group(0).replace(declaration.group(1), '!' + str(next_id) + ' = !{', 1).replace('!"native_read",', '!"original_alias",', 1)
                    text = re.sub(r'(call[^\n]*), !ebpfos.native.entry !\d+', r'\1, !ebpfos.native.entry !' + str(next_id), text) + '\n' + alias + '\n'
                elif change == 'call_metadata':
                    text = re.sub(r'(call[^\n]*), !ebpfos.native.entry !\d+', r'\1', text)
                else:
                    component = 2 if change == 'function' else 3
                    pattern = r'(!\d+ = !\{!"native_read", !"native_read", i32 )(\d+)(, i32 )(\d+)(\})'
                    def stale(match):
                        groups = list(match.groups())
                        position = 1 if component == 2 else 3
                        groups[position] = str(int(groups[position]) + 1)
                        return ''.join(groups)
                    text, count = re.subn(pattern, stale, text)
                    assert count, label
                modified = work / (label + '.ll')
                modified.write_text(text)
                run(['llvm-as-18', modified, '-o', before])
            run([*pipeline, '-passes=ebpfos-native-global-reads,verify', before, '-o', after], env)
            original = run(['llvm-dis-18', before, '-o', '-'])
            transformed = run(['llvm-dis-18', after, '-o', '-'])
            bound = next(x for x in transformed.splitlines() if x.startswith('@' + symbol + ' ='))
            assert ('section ".ksyms"' in bound) == accepted, (label, bound)
            if accepted:
                old = next(x for x in original.splitlines() if x.startswith('@' + symbol + ' ='))
                assert (' constant ' in old) == (' constant ' in bound), label
                run(['llvm-diff-18', before, after])
                again = work / (label + '-again.bc')
                run([*pipeline, '-passes=ebpfos-native-global-reads,verify', after, '-o', again], env)
                assert normalized(transformed) == normalized(run(['llvm-dis-18', again, '-o', '-'])), label
            else:
                assert normalized(original) == normalized(transformed), label
            print(label + ' PASS', flush=True)


if __name__ == '__main__':
    main()
