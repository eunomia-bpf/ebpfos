"""Distinct LTO symbols with one source spelling retain their real BTF names."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import build


def test_distinct_native_symbols(tmp_path):
    encoder = os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder under test')
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    for name, amount in [('first', 1), ('second', 2)]:
        source = tmp_path/(name+'.c')
        source.write_text('static __attribute__((noinline)) long callback(long x){return x+'+str(amount)+';}\n'
                          'long (*volatile '+name+')(long)=callback;\n')
        subprocess.run(['clang-18', '-g', '-O2', '-flto=full', '-c', source,
                        '-o', tmp_path/(name+'.o')], check=True)
    source = tmp_path/'main.c'
    source.write_text('extern long (*volatile first)(long),(*volatile second)(long); '
                      'int main(void){return first(3)!=4 || second(3)!=5;}')
    image = tmp_path/'image'
    subprocess.run(['clang-18', '-g', '-O2', '-flto=full', '-fuse-ld=lld',
                    '-Wl,--load-pass-plugin='+str(plugin), source, tmp_path/'first.o',
                    tmp_path/'second.o', '-o', image], check=True)
    subprocess.run([image], check=True)
    symbols = subprocess.check_output(['llvm-nm-18', '--defined-only', image], text=True)
    names = [line.split()[-1] for line in symbols.splitlines() if line.split()[-1].startswith('callback')]
    assert len(names) == 2
    btf = tmp_path/'image.btf'
    subprocess.run([encoder, '-J', '--btf_features=optimized_func,consistent_func',
                    '--btf_encode_detached='+str(btf), image], check=True)
    entries = tmp_path/'entries.json'
    entries.write_text(json.dumps([dict(target=name) for name in names]))
    catalog = tmp_path/'catalog.json';catalog.write_text('{}')
    output = tmp_path/'targets.json'
    subprocess.run([build('whole_kernel/native_targets.cpp'), btf, entries, catalog, output], check=True)
    assert not json.loads(output.read_text())['unbound']
