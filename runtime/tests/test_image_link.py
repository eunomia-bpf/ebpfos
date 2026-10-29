"""Compiler metadata for trusted image transactions, without kernel execution."""
import shutil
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
    plan = prepare(entries, tmp_path / 'plan', readelf=readelf)
    sizes = dict(line.split('\t') for line in (plan.parent/'frames-0.tsv').read_text().splitlines())
    assert int(sizes['body']) >= 16
    assert (plan.parent/'object-0.o').resolve() == obj
    from tools.aot.frames import frames
    direct = prepare(entries, tmp_path/'direct', frame_reader=frames)
    assert (direct.parent/'frames-0.tsv').read_bytes() == (plan.parent/'frames-0.tsv').read_bytes()
    # Normal verification can compute its frame use without this optional
    # compiler section. Preparation must not invent a zero trusted frame.
    subprocess.run([clang, '-target', 'bpf', '-O2', '-g', '-c', source, '-o', obj], check=True)
    entries[0]['tier'] = 'auto'
    plan = prepare(entries, tmp_path / 'missing', readelf=readelf)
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
    for label, reader in [('readelf', None), ('ELF', frames)]:
        plan = prepare(entries, tmp_path/label, readelf=readelf, frame_reader=reader)
        assert (plan.parent/'frames-0.tsv').read_text() == ''
