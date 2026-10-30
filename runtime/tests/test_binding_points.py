"""Binding discovery follows types rather than a list of Linux interfaces."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest
from tests.toolchain import build

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def binding_tool():
    if not shutil.which('llvm-config-18') or not shutil.which('clang++-18'):
        pytest.skip('LLVM 18 is needed for the source reader')
    return build('btf/binding_points.cpp')


def test_all_shapes_without_interface_names(binding_tool, tmp_path):
    source = tmp_path / 'source.c'
    source.write_text('''
typedef long (*method)(long);
struct methods { unsigned flags; method call; };
typedef const struct methods qualified_methods;
struct nested { method callbacks[3]; };
union alias { method first; method second; };
struct owner {
 qualified_methods *table;
 struct owner *next;
 struct nested embedded[2];
 union alias overlapping;
 void (*deferred)(struct owner *);
 int *data;
};
struct owner root;
struct methods complete_table;
long actual(long v) { return v + 1; }
''')
    obj, ir, out = (tmp_path / n for n in ('source.o', 'source.ll', 'bindings.json'))
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', str(source), '-o', str(obj)], check=True)
    # Source-only definitions survive even when image BTF omitted a function.
    source.write_text(source.read_text() + '\nlong absent_from_btf(void) { return 3; }\n'
                      'struct source_only { void (*callback)(void); }; struct source_only source_root;\n')
    subprocess.run(['clang-18', '-g', '-S', '-emit-llvm', '-O0', str(source), '-o', str(ir)], check=True)
    subprocess.run([str(binding_tool), '--btf', str(obj), '--source', str(ir), '--out', str(out)], check=True)
    facts = json.loads(out.read_text())
    entries = {e['name']: e for e in facts['entries']}
    assert entries['actual']['btf_ids'] and entries['actual']['source']
    assert not entries['absent_from_btf']['btf_ids']
    assert entries['absent_from_btf']['source'][0]['source'] == str(source)
    records = {r['name']: r for r in facts['records']}
    slots = {s['path']: s for s in records['owner']['slots']}
    assert set(slots) == {'table', 'next', 'embedded[].callbacks[]', 'overlapping.first',
                          'overlapping.second', 'deferred'}
    assert slots['table']['kind'] == 'operations_pointer'
    assert slots['deferred']['kind'] == 'callback'
    assert [a['elements'] for a in slots['embedded[].callbacks[]']['arrays']] == [2, 3]
    assert [a['stride_bits'] for a in slots['embedded[].callbacks[]']['arrays']] == [192, 64]
    assert slots['overlapping.first']['bit_offset'] == slots['overlapping.second']['bit_offset']
    # Recursive records remain finite. A record containing its own callback
    # is also an operations-pointer shape; this infers no ownership contract.
    assert slots['next']['kind'] == 'operations_pointer'
    source_records = {r['name']: r for r in facts['source_records']}
    assert source_records['source_only']['slots'][0]['path'] == 'callback'
    assert source_records['source_only']['slots'][0]['kind'] == 'callback'
