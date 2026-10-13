#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Match source scalar reads against the selected kernel's actual helper IR."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def run(command, env=None):
    result = subprocess.run(list(map(str, command)), env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--vmlinux', type=Path, required=True)
    args = parser.parse_args()
    assert (args.vmlinux.parent / 'kernel/bpf/helpers.o').exists()
    with tempfile.TemporaryDirectory(prefix='stock-helper-read-') as directory:
        work = Path(directory)
        (work / 'empty.def').write_text('')
        env = {**os.environ, 'EBPFOS_NATIVE_SET': str(work / 'empty.def'),
               'EBPFOS_TYPE_BTF': str(args.vmlinux.absolute())}
        declaration = 'int cpu_number __attribute__((section(".data..percpu..hot..cpu_number")));'
        body = 'unsigned value; asm("movl %%gs:%1, %0" : "=r"(value) : "m"(cpu_number)); return value;'
        cases = [
            ('exact', declaration, body, True),
            ('equivalent_spelling', declaration, body.replace('movl ', 'movl  '), True),
            ('other_symbol', declaration.replace('cpu_number', 'other_number'),
             body.replace('cpu_number', 'other_number'), False),
            ('private_symbol', 'static ' + declaration, body, False),
            ('other_section', declaration.replace('.hot..cpu_number', '.different'), body, False),
            ('volatile', declaration, body.replace('asm(', 'asm volatile('), False),
            ('memory_barrier', declaration, body.replace('"m"(cpu_number));', '"m"(cpu_number) : "memory");'), False),
            ('wrong_segment', declaration, body.replace('%%gs', '%%fs'), False),
            ('changed_result', declaration, body.replace('movl %%gs:%1, %0', 'movl %%gs:%1, %0; addl $1, %0'), False),
            ('shifted_source', declaration, body.replace('"m"(cpu_number)', '"m"(*((int *)&cpu_number + 1))'), False),
        ]
        for label, data, expression, accepted in cases:
            source = work / (label + '.c')
            source.write_text(data + '\nunsigned read_value(void) { ' + expression + ' }\n')
            before, after = work / (label + '.bc'), work / (label + '-after.bc')
            run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', before])
            run(['opt-18', '-load-pass-plugin=' + str(args.plugin.absolute()),
                 '-passes=ebpfos-native-set,verify', before, '-o', after], env)
            original = run(['llvm-dis-18', before, '-o', '-'])
            transformed = run(['llvm-dis-18', after, '-o', '-'])
            assert ('!ebpfos.stock.scalar.read' in transformed) == accepted, label
            if accepted:
                assert 'inttoptr (i64 8 to ptr)()' in transformed, label
                assert 'trunc i64' in transformed, label
                assert 'asm "movl' not in transformed, label
            else:
                normalize = lambda text: '\n'.join(line for line in text.splitlines()
                                                  if not line.startswith('; ModuleID ='))
                assert normalize(original) == normalize(transformed), label
            print(label + ' PASS')
        # Missing retained helper bodies leave the source and its metadata alone.
        plain = work / 'descriptor'
        plain.mkdir()
        (plain / 'vmlinux').symlink_to(args.vmlinux.absolute())
        source = work / 'exact.bc'
        output = work / 'missing-provider.bc'
        run(['opt-18', '-load-pass-plugin=' + str(args.plugin.absolute()),
             '-passes=ebpfos-native-set,verify', source, '-o', output],
            {**env, 'EBPFOS_TYPE_BTF': str(plain / 'vmlinux')})
        assert '!ebpfos.stock.scalar.read' not in run(['llvm-dis-18', output, '-o', '-'])
        print('missing_provider PASS')


if __name__ == '__main__':
    main()
