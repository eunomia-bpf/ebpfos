from tools import toolchain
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
    return toolchain.path('test-btf-binding_points')


def test_all_shapes_without_interface_names(binding_tool, tmp_path):
    source = tmp_path / 'source.c'
    source.write_text('''
typedef long (*method)(long);
struct methods { unsigned flags; method call; };
typedef const struct methods qualified_methods;
struct nested { method callbacks[3]; };
struct matrix { method callbacks[2][3]; };
union alias { method first; method second; };
struct owner {
 qualified_methods *table;
 struct nested *array_table;
 const struct matrix *matrix_table;
 struct owner *next;
 struct nested embedded[2];
 union alias overlapping;
 void (*deferred)(struct owner *);
 int *data;
};
struct owner root;
struct methods complete_table;
method global_callback;
struct methods method_tables[2];
long actual(long v) { return v + 1; }
''')
    obj, ir, out = (tmp_path / n for n in ('source.o', 'source.ll', 'bindings.json'))
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', str(source), '-o', str(obj)], check=True)
    # Source-only definitions survive even when image BTF omitted a function.
    source.write_text(source.read_text() + '\nlong absent_from_btf(void) { return 3; }\n'
                      'struct source_only { void (*callback)(void); }; struct source_only source_root;\n'
                      'struct flexible { long flags; method callbacks[]; }; struct flexible flexible_root;\n')
    subprocess.run(['clang-18', '-g', '-S', '-emit-llvm', '-O0', str(source), '-o', str(ir)], check=True)
    subprocess.run([str(binding_tool), '--btf', str(obj), '--source', str(ir), '--out', str(out)], check=True)
    facts = json.loads(out.read_text())
    entries = {e['name']: e for e in facts['entries']}
    assert entries['actual']['btf_ids'] and entries['actual']['source']
    assert not entries['absent_from_btf']['btf_ids']
    assert entries['absent_from_btf']['source'][0]['source'] == str(source)
    records = {r['name']: r for r in facts['records']}
    slots = {s['path']: s for s in records['owner']['slots']}
    assert set(slots) == {'table', 'array_table', 'next', 'embedded[].callbacks[]', 'overlapping.first',
                          'overlapping.second', 'deferred'}
    assert slots['table']['kind'] == 'operations_pointer'
    assert slots['array_table']['kind'] == 'operations_pointer'
    assert slots['deferred']['kind'] == 'callback'
    assert [a['elements'] for a in slots['embedded[].callbacks[]']['arrays']] == [2, 3]
    assert [a['stride_bits'] for a in slots['embedded[].callbacks[]']['arrays']] == [192, 64]
    assert slots['overlapping.first']['bit_offset'] == slots['overlapping.second']['bit_offset']
    # Recursive records remain finite. A record containing its own callback
    # is also an operations-pointer shape; this infers no ownership contract.
    assert slots['next']['kind'] == 'operations_pointer'
    storage = {s['name']: s for s in facts['storage']}
    assert storage['global_callback']['slots'][0]['kind'] == 'callback'
    table_slot, = storage['method_tables']['slots']
    assert table_slot['path'] == '[].call'
    assert table_slot['arrays'] == [dict(elements=2, stride_bits=128)]
    source_records = {r['name']: r for r in facts['source_records']}
    source_slots = {s['path']: s for s in source_records['owner']['slots']}
    # Image BTF retained only a forward declaration for this pointer-only
    # record. Its complete source shape still supplies the binding point.
    assert source_slots['matrix_table']['kind'] == 'operations_pointer'
    assert [a['stride_bits'] for a in source_slots['embedded[].callbacks[]']['arrays']] == [192, 64]
    assert [a['elements'] for a in source_records['matrix']['slots'][0]['arrays']] == [2, 3]
    assert [a['stride_bits'] for a in source_records['matrix']['slots'][0]['arrays']] == [192, 64]
    assert source_records['source_only']['slots'][0]['path'] == 'callback'
    assert source_records['source_only']['slots'][0]['kind'] == 'callback'

    flexible, = source_records['flexible']['slots']
    assert flexible['path'] == 'callbacks[]'
    assert flexible['arrays'] == [dict(elements=None, stride_bits=64, storage_tail=True)]
    source_storage = {s['name']: s for s in facts['source_storage']}
    assert source_storage['source_root']['slots'][0]['kind'] == 'callback'
    assert source_storage['global_callback']['slots'][0]['path'] == ''


def test_optimized_private_members_keep_every_holder(binding_tool, tmp_path):
    image_source = tmp_path / 'image.c'
    image_source.write_text('long image_entry(long x) { return x; }\n')
    image = tmp_path / 'image.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c',
                    str(image_source), '-o', str(image)], check=True)
    source = tmp_path / 'holders.c'
    source.write_text('''
volatile long sink;
static __attribute__((always_inline)) inline long shared(long x) {
 sink += x; return sink;
}
static __attribute__((always_inline)) inline long nested(long x) {
 return shared(x + 1);
}
long first(long x) { return nested(x); }
long second(long x) { return shared(x); }
''')
    ir, out = tmp_path / 'source.ll', tmp_path / 'bindings.json'
    subprocess.run(['clang-18', '-g', '-S', '-emit-llvm', '-O2',
                    str(source), '-o', str(ir)], check=True)
    assert 'define internal' not in ir.read_text()
    subprocess.run([str(binding_tool), '--btf', str(image), '--source', str(ir),
                    '--out', str(out)], check=True)
    entries = {e['name']: e for e in json.loads(out.read_text())['entries']}
    assert entries['shared']['btf_ids'] == []
    assert {s['private_in'] for s in entries['shared']['source']} == {'first', 'second'}
    assert {s['private_in'] for s in entries['nested']['source']} == {'first'}
    assert all(s['line'] and s['module'] == str(ir) for s in entries['shared']['source'])
    assert all('private_in' not in s for name in ('first', 'second') for s in entries[name]['source'])
