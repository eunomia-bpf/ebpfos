# SPDX-License-Identifier: GPL-2.0-only
"""Attribute address samples to the selected process or a background worker."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import sys

DELAYED = 'ext4_es_is_delayed'
OFFSETS = {DELAYED: 4, 'ext4_buffer_uptodate': 3, 'ext4_can_extents_be_merged': 5}


def records(out, scope):
    def read(key):
        return gzip.open(out / 'guest' / (key + '.gz'), 'rt').read().strip()

    def doc(key):
        return json.loads(read(key))

    assert read('launch.rc') == read(scope + '.rc') == '0'
    pub = doc(scope + '.json')
    assert pub['policy'] == 'safe' and pub['tier'] == 'verified' and pub['scope'] == scope
    assert pub['entry_tiers'] == dict.fromkeys(OFFSETS, 'verified')
    assert pub['pid'] == (int(read('target')) if scope == 'pid' else None)
    assert pub['cgroup'] == ('/sys/fs/cgroup/inside' if scope == 'cgroup' else None)
    assert doc(scope + '.rollback')['rolled_back'] == pub['id']
    assert doc(scope + '.remaining') == doc('before.list') == doc('after.list') == []
    programs = {}
    for row in read('programs').splitlines():
        _, name, addr, length, verified = row.split()
        assert int(length) > 0 and int(verified) > 0 and name not in programs
        programs[name] = int(addr, 16)
    phases = ['before', scope, 'after']
    if scope == 'cgroup':
        phases.insert(2, 'outside')
    for phase in phases:
        live = phase in (scope, 'outside')
        if live:
            active, = doc(phase + '.list')
            assert not active.pop('kernel')['detached'] and active == pub
        for control in list(OFFSETS)[1:]:
            prefix = phase + '-' + control
            pid, group, lookups, data = read(prefix + '.out').splitlines()
            assert group == ('0::/inside' if phase == 'cgroup' else '0::/')
            assert lookups == '32 delayed data and hole lookups matched'
            assert data == '32 written blocks and 31 holes matched'
            assert not read(prefix + '.err') and not read(prefix + '.decode')
            addresses = {}
            for row in read(prefix + '.sites').splitlines():
                name, native, *jit = row.split()
                symbol, = [s.split()[0] for s in read(phase + '.syms').splitlines() if s.split()[2] == name]
                assert int(symbol, 16) + OFFSETS[name] == int(native, 16)
                addresses[native] = name, 'native'
                assert len(jit) == int(live)
                if live:
                    assert int(jit[0], 16) == programs[name[:15]] + (51 if name == DELAYED else 0)
                    addresses[jit[0]] = name, 'compiled'
            assert len(addresses) == (4 if live else 2)
            hits = Counter()
            for block in read(prefix + '.samples').split('\n\n'):
                header, top, *_ = block.splitlines()
                task, tid, addr = re.fullmatch(
                    r'(\S+)\s+(\d+)\s+\[\d+\]\s+[\d.]+:\s+1 mem:0x([0-9a-f]+):x:', header.strip()).groups()
                name, body = addresses[addr]
                assert top.split()[0] == addr and name + '+' in top
                if name == DELAYED:
                    assert task == 'work' and tid == pid
                    assert '__es_find_extent_range+' in block and 'ext4_ext_map_blocks+' in block
                    seek = 'ext4_llseek+' in block
                    assert seek != ('ext4_buffered_write_iter+' in block)
                    path = 'seek' if seek else 'write'
                else:
                    assert name == control
                    path = 'background' if task.startswith('kworker/') else 'foreground'
                hits[path, body] += 1
            yield [phase, control, *(hits[path, body] for path in ('seek', 'write', 'foreground', 'background')
                                      for body in ('native', 'compiled'))]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('job,scope,phase,control,seek_native,seek_compiled,write_native,write_compiled,'
                    'control_native,control_compiled,worker_native,worker_compiled'.split(','))
    for arg in sys.argv[1:]:
        job, scope, folder = arg.split(':', 2)
        for row in records(Path(folder), scope):
            writer.writerow([int(job), scope, *row])
