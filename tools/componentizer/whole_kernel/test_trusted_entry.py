"""Native component entry preparation preserves the C body and prototype."""
import subprocess

import pytest

from tests.toolchain import build
from runtime.link.image import compile_trusted, prepare


@pytest.mark.parametrize('body', [
    'long entry(long *p, unsigned long n) { long sum=0; while(n) sum+=p[--n]; return sum; }',
    'long entry(long *p, long (*callback)(long *)) { return callback(p); }',
])
def test_trusted_reachability_preserves_body(tmp_path, body):
    source = tmp_path/'source.c'
    source.write_text(body)
    before, after = tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', before], check=True)
    subprocess.run([build('whole_kernel/batch_driver.cpp'), '--input', before, '--entry', 'entry',
                    '--trusted-entry', '--native-export-names', '--entry-section', 'socket',
                    '--out', after], check=True)
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=entry', path, '-o', tmp_path/(name+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc', tmp_path/'after.root.bc'], check=True)
    subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v4', '-stack-size-section', '-filetype=obj',
                    after, '-o', tmp_path/'source.o'], check=True)
    sections = subprocess.check_output(['llvm-readelf-18', '-S', tmp_path/'source.o'], text=True)
    assert '.stack_sizes' in sections
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert '__wk_load_test' not in text
    assert '.bss' not in sections and '.data' not in sections and '.maps' not in sections


@pytest.mark.parametrize('sleepable', [False, True])
def test_component_has_one_program_per_entry(tmp_path, sleepable):
    source = tmp_path/'component.c'
    source.write_text(('__attribute__((section("component.s/first"))) ' if sleepable else '') +
                      'long first(long *p){return *p;} long second(long *p){return p[1];}')
    ir = tmp_path/'component.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    entries = [dict(ir=str(ir), function=n, target=n, tier=t)
               for n, t in [('first', 'auto'), ('second', 'verified')]]
    compiled = compile_trusted(entries, tmp_path/'out', driver=build('whole_kernel/batch_driver.cpp'),
                               codegen='llc-18')
    assert len({e['object'] for e in compiled}) == 1
    assert len({e['program'] for e in compiled}) == 2
    prepare(compiled, tmp_path/'out')
    sections = subprocess.check_output(['llvm-readelf-18', '-S', compiled[0]['object']], text=True)
    assert ('component.s/first' if sleepable else 'component/first') in sections
    assert 'component/second' in sections
