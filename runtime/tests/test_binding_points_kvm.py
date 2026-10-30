"""Discover the real guest's binding shapes through its own BTF."""
import gzip
import json
import os
from pathlib import Path

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
def test_binding_points(request, tmp_path):
    supplied = os.environ.get('EBPFOS_BINDING_TOOL')
    if not supplied:
        pytest.skip('set EBPFOS_BINDING_TOOL to the static BTF/source reader')
    output = request.config.getoption('--guest-results')
    image = request.config.getoption('--kernel-image')
    assert output and image
    files = {'binding-points': Path(supplied)}
    source = os.environ.get('EBPFOS_BINDING_SOURCE')
    if source:
        files['source.bc'] = Path(source)
    guest(tmp_path, output, image, files,
          '/binding-points --btf /sys/kernel/btf/vmlinux '
          + ('--source /source.bc ' if source else '') + '--out /output/bindings.json\n'
          'echo "$?" > /output/discovery.rc\n', 'discovery', memory_mib=2048,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'discovery' / (name + '.gz')).read_bytes())

    assert read('discovery.rc').strip() == b'0'
    facts = json.loads(read('bindings.json'))
    records = {r['name']: {s['path']: s for s in r['slots']} for r in facts['records']}
    # This is a focused check of requested Linux shapes, not a coverage census.
    for record, member in [('file', 'f_op'), ('inode', 'i_op'), ('address_space', 'a_ops'),
                           ('sock', '__sk_common.skc_prot'), ('task_struct', 'sched_class'),
                           ('work_struct', 'func'), ('timer_list', 'function')]:
        assert member in records[record], (record, member)
    for record, member in [('file_operations', 'read_iter'), ('inode_operations', 'getattr'),
                           ('address_space_operations', 'read_folio'), ('sched_class', 'yield_task')]:
        assert records[record][member]['kind'] == 'callback'
    assert any(e['name'] == 'ext4_file_read_iter' and e['btf_ids'] for e in facts['entries'])
    if source:
        assert any(e['name'] == 'l9_source_entry' and e['source'] and not e['btf_ids'] for e in facts['entries'])
        assert any(r['name'] == 'l9_source_only' and r['slots'][0]['path'] == 'callback' for r in facts['source_records'])
