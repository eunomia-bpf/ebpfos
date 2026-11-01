"""Compiler metadata for trusted image transactions, without kernel execution."""
import shutil
import json
import subprocess

import pytest

from runtime.link.image import prepare


def test_compiler_frames(tmp_path):
    clang, readelf = shutil.which('clang-18'), shutil.which('llvm-readelf-18')
    if not clang or not readelf:
        pytest.skip('requires LLVM 18')
    source = tmp_path / 'source.c'
    source.write_text('long body(long v) { volatile long a[4]; a[0]=v; a[3]=v+3; return a[0]+a[3]; }')
    obj = tmp_path / 'source.o'
    subprocess.run([clang, '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                    '-c', source, '-o', obj], check=True)
    entries = [dict(object=str(obj), program='root', target='body', tier='trusted')]
    plan = prepare(entries, tmp_path / 'plan')
    sizes = dict(line.split('\t') for line in (plan.parent/'frames-0.tsv').read_text().splitlines())
    assert int(sizes['body']) >= 16
    assert (plan.parent/'object-0.o').resolve() == obj
    records = json.loads(subprocess.check_output([readelf, '--elf-output-style=JSON',
                         '--stack-sizes', obj], text=True))[0]['StackSizes']
    expected = {name: str(row['Entry']['Size']) for row in records for name in row['Entry']['Functions']}
    assert sizes == expected
    # Boot text is admitted, with its compiler frames, after Linux has freed
    # its original entry. Mixed section identities still need live binding.
    for index, (sections, live) in enumerate([(['.init.text', '.init.text.body'], False),
                                            (['.init.text', '.text'], True),
                                            (['.init.textual'], True), ([], True)]):
        entries[0]['source_sections'] = sections
        boot = prepare(entries, tmp_path / ('boot-'+str(index)))
        row = boot.read_text().strip().split('\t')
        assert (row[-2:] != ['0', 'table']) == live
        assert (boot.parent/'object-0.o').resolve() == obj
        assert (boot.parent/'frames-0.tsv').read_text() == (plan.parent/'frames-0.tsv').read_text()
    # Normal verification can compute its frame use without this optional
    # compiler section. Preparation must not invent a zero trusted frame.
    subprocess.run([clang, '-target', 'bpf', '-O2', '-g', '-c', source, '-o', obj], check=True)
    entries[0]['tier'] = 'auto'
    plan = prepare(entries, tmp_path / 'missing')
    assert (plan.parent/'frames-0.tsv').read_text() == ''

    # A malformed legacy section must not block a real load which can use
    # verifier-computed or C4 BTF frames. Both metadata decoders leave an
    # empty legacy table, rather than retaining an incomplete record.
    from tools.aot.frames import frames
    damaged = tmp_path/'invalid-stack.bin'
    damaged.write_bytes(b'\xff'*40)
    corrupt = tmp_path/'invalid.o'
    subprocess.run(['llvm-objcopy-18', '--add-section=.stack_sizes='+str(damaged),
                    obj, corrupt], check=True)
    entries[0]['object'] = str(corrupt)
    plan = prepare(entries, tmp_path/'invalid')
    assert (plan.parent/'frames-0.tsv').read_text() == ''


def test_table_only_entries_share_their_original_storage_plan(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long first(long x){return x+1;} long second(long x){return x+2;}')
    obj = tmp_path/'source.o'
    subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',source,'-o',obj],check=True)
    entries = [dict(object=str(obj),program=name,target='shared_callback',tier='verified',
                    text_target=False,operations_bindings=[dict(table='original_storage',
                    slot=field,function=name)]) for name,field in [('first','nested.call'),('second','other[1]')]]
    plan = prepare(entries,tmp_path/'image')
    rows = [line.split('\t') for line in plan.read_text().splitlines()]
    assert all(row[-2:]==['0','table'] for row in rows)
    assert (plan.parent/'operations.tsv').read_text().splitlines()==[
        'object-0.o\toriginal_storage\tnested.call\tfirst',
        'object-0.o\toriginal_storage\tother[1]\tsecond']
    # Preparing a later text-only transaction must remove obsolete bindings.
    prepare([dict(object=str(obj),program='first',target='first',tier='verified')],plan.parent)
    assert (plan.parent/'operations.tsv').read_text()==''


def test_same_named_table_manifest_retains_each_storage_location(tmp_path):
    obj=tmp_path/'source.o';obj.touch()
    bindings=[dict(table='methods',slot='call',function='callback',marker=marker,
                   native_section='.rodata',native_offset=offset)
              for marker,offset in [('left',0),('right',32)]]
    plan=prepare([dict(object=str(obj),program='callback',target='callback',tier='verified',
                       text_target=False,operations_bindings=bindings)],tmp_path/'image')
    assert (plan.parent/'operations.tsv').read_text().splitlines()==[
        'object-0.o\tmethods\tcall\tcallback\tleft\t.rodata\t0',
        'object-0.o\tmethods\tcall\tcallback\tright\t.rodata\t32']
