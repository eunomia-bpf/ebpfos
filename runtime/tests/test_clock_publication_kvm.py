# SPDX-License-Identifier: GPL-2.0-only
"""Check publication of prepared timestamp and filesystem readers."""
import gzip
import json
import os
import struct
import subprocess

import pytest

from runtime.tests.fixtures.safety_policy import check_publications, ordinary_entries
from tools import toolchain
from tools.aot.elf import ELF, btf_dump
from tools.kvm_guest import guest


@pytest.mark.guest
def test_clock_publication(request, tmp_path):
    check_readers(request, tmp_path, 'clock', dict(rdtsc={}, native_sched_clock={}),
                  ('safe', 'livepatch'))


@pytest.mark.guest
def test_ext4_publication(request, tmp_path):
    extent = 'safe policy: untrusted read requires a known memory extent'
    nullable = "invalid mem access 'untrusted_ptr_or_null_'"
    cases = dict(ext4_buffer_uptodate={}, ext4_has_journal_option={})
    for name in ('block_bitmap', 'inode_bitmap', 'inode_table', 'free_group_clusters',
                 'free_inodes_count', 'itable_unused_count', 'get_group_number',
                 'get_group_no_and_offset', 'orphan_file_empty'):
        cases['ext4_' + name] = {'safe': extent}
    cases['ext4_inode_blocks'] = {'safe': nullable}
    cases['ext4_get_stripe_size'] = {}
    check_readers(request, tmp_path, 'ext4', cases, ('safe',))


def check_readers(request, tmp_path, group, cases, policies):
    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip(f'provide --runtime-tree with prepared {group} bodies')
    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results') / f'{group}-publication'
    output.mkdir(parents=True, exist_ok=True)
    if group == 'clock':
        descriptor, = (t['id'] for t in btf_dump(native)
                       if t['kind'] == 'FUNC' and t['name'] == 'bpf_ebpfos_kop_rdtsc')
    census = toolchain.path('census-unit')
    plugin = toolchain.path('btf-types.so')
    codegen = toolchain.path('bpf-codegen')
    entries = {}
    for name in cases:
        unit = providers[name][0]
        work = tmp_path / name
        work.mkdir()
        typed, body = work / 'typed.bc', work / 'body.bc'
        subprocess.run([census, '--type-btf', native, prepared / unit / 'load.bc', name, typed],
                       check=True)
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                        '-passes=ebpfos-btf-native-object-descriptions,verify', typed, '-o', body],
                       env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)), check=True)
        subprocess.run([census, '--bindings', body, name, work / 'bindings.tsv'], check=True)
        with (work / 'bindings.tsv').open() as src, (work / 'ids.csv').open('w') as dst:
            subprocess.run([tree / 'compiler/koperation-ids', native], stdin=src, stdout=dst,
                           check=True)
        obj = work / 'version.o'
        # Zero disables striping when the on-disk superblock is absent.
        guard = ['--null-read-zero=' + name] if name == 'ext4_get_stripe_size' else []
        subprocess.run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '-stack-size-section',
                        '--koperation-bindings=' + str(work / 'ids.csv'), '--aot-pool-namespace=' + unit,
                        *guard, '--source-invariants', body, '-o', obj], check=True)
        sections = ELF(obj, machine=247).sections
        assert not any(s.data for s in sections if s.name == '.bpf.native')
        code, = (s.data for s in sections if s.name == 'component/' + name)
        # Require the checked operation itself, even if the source body changes.
        if group == 'clock':
            assert (0x85, 0x40, 0, descriptor) in struct.iter_unpack('<BBhi', code), name
        entries[name] = obj

    files = {}
    launch = """set -e
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
/bin/busybox cat /sys/kernel/notes > /output/kernel.notes
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf
""" + ordinary_entries(tmp_path, files, entries, policies)
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, group,
          memory_mib=1024, retire_staging=True)
    raw = output / group
    assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
    sections = ELF(native).sections
    for filename, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (filename + '.gz')) as stream:
            assert expected and stream.read() == expected
    check_publications(raw, cases, policies)
