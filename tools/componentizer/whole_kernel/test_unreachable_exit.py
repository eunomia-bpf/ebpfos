"""A source no-return call must not fall into the next BPF subprogram."""
import os
import re
import subprocess

import pytest


@pytest.mark.parametrize('optimization', ['-O0', '-O2'])
def test_unreachable_subprogram_boundary(tmp_path, optimization):
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    source = tmp_path/'exit.c'
    source.write_text('''
    extern __attribute__((noreturn)) void finish(long);
    __attribute__((noinline)) long exiting(long value) { finish(value); }
    __attribute__((noinline)) long conditional(long value) {
      if (value) finish(value);
      return 7;
    }
    __attribute__((noinline)) void unreachable(void) { __builtin_unreachable(); }
    ''')
    ir, output = tmp_path/'exit.bc', tmp_path/'exit.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', optimization,
                    '-emit-llvm', '-c', source, '-o', ir], check=True)
    subprocess.run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
                    ir, '-o', output], check=True)
    text = subprocess.check_output(['llvm-objdump-18', '-d', output], text=True)
    names = ['exiting', 'conditional', 'unreachable']
    bodies, current = {}, None
    sections = re.split(r'\n[0-9a-f]+ <([^>]+)>:\n', text)
    for label, body in zip(sections[1::2], sections[2::2]):
        if label in names:
            current = label
            bodies[current] = ''
        if current:
            bodies[current] += body
    for name in names:
        assert name in bodies
        instructions = [line for line in bodies[name].splitlines() if re.match(r'\s*\d+:', line)]
        assert instructions and instructions[-1].endswith('exit'), bodies[name]
    assert 'call' in bodies['exiting']
    assert '0x7' in bodies['conditional']
