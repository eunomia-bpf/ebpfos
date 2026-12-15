# SPDX-License-Identifier: GPL-2.0-only
"""Observe the scheduler leaf on a paced task in the matching guest."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys

from run import SEGMENTS, check_image, pelt_values
from runtime.tests.fixtures.safety_policy import component_files
from tools.aot.elf import ELF
from tools.eval.workloads.applications import runtime_dependencies
from tools.kvm_guest import guest


def check(raw, sections):
    check_image(raw, sections)

    def read(name):
        with gzip.open(raw / (name + '.gz'), 'rt') as stream:
            return stream.read().strip()

    assert read('launch.rc') == '0', read('launch.err')
    log = read('kernel.log')
    assert not any(m in log for m in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
    pid = int(read('target'))
    result = json.loads(read('publish'))
    assert result['policy'] == 'safe' and result['entry_tiers'] == {SEGMENTS: 'verified'}
    assert result['component'] == SEGMENTS and result['tier'] == 'verified'
    assert result['scope'] == 'pid' and result['pid'] == pid
    assert json.loads(read('before.list')) == json.loads(read('after.list')) == []
    active, = json.loads(read('active.list'))
    assert active['id'] == result['id'] == json.loads(read('rollback'))['rolled_back']
    assert all(active[key] == value for key, value in result.items())
    rule = active['kernel']
    assert rule['type'] == 'kernel_rule' and not rule['detached']
    program = json.loads(read('program.json'))
    assert rule['versions'] == 1 and rule['program_id'] > 0
    assert program['id'] > 0 and program['id'] != rule['program_id'] and program['entry'] > 0
    assert re.fullmatch(r'bpf_prog_[0-9a-f]{16}_' + SEGMENTS, program['symbol'])
    native, se, rq = read('sites').split()
    jit = format(program['entry'], 'x')
    returns = {se: '__update_load_avg_se+0x180', rq: '__update_load_avg_cfs_rq+0x18b'}
    assert len({native, jit, se, rq}) == 4
    for phase in ('before', 'active', 'after'):
        assert read(phase + '.done') == f'{pid} 48 {48 * 199999 * 100000}'
        samples = read(phase + '.samples') + '\n'
        hits = re.findall(r'python3\.12\s+(\d+)\s+.*?mem:0x(\w+):x:[ \t]*\n'
                          r'\s*(\w+) (\S+) .*?\n((?:[ \t]+.*\n)+)', samples)
        assert len(hits) == samples.count('mem:') > 0, phase
        expected = jit if phase == 'active' else native
        entry = program['symbol'] + '+0x0' if phase == 'active' else SEGMENTS + '+0x7'
        frames = {expected: entry, **returns}
        for task, site, ip, frame, stack in hits:
            assert int(task) == pid and site == ip and frames[site] == frame, (phase, frame)
            if site == native:
                assert any(symbol in stack for symbol in returns.values())
        # A JIT entry need not unwind to its kernel caller. Sample both
        # return addresses independently and count adjacent pairs only.
        sites = [hit[1] for hit in hits]
        pairs = Counter(b for a, b in zip(sites, sites[1:]) if a == expected and b in returns)
        print(phase, 'entries', sites.count(expected), 'returns', sites.count(se), sites.count(rq),
              'paired', pairs[se], pairs[rq])
        assert pairs[se] and pairs[rq]
        assert 2 * sum(pairs.values()) == len(sites)


def main(tree, source, out, *, replay):
    pelt_values(tree, source / 'fair', source, replay=True)
    kernel = ELF(tree / 'inputs/native.vmlinux', relocatable=False)
    (_, _, index, addr, size), = (f for f in kernel.functions() if f[1] == SEGMENTS)
    section = kernel.sections[index]
    pos = addr - section.header[3]
    # The second instruction is past the redirected entry.
    assert size > 8 and section.data[pos:pos+9] == bytes.fromhex('48 81 ff e0 07 00 00 77 2e')
    for name, offset in [('__update_load_avg_se', 0x180), ('__update_load_avg_cfs_rq', 0x18b)]:
        (_, _, index, base, size), = (f for f in kernel.functions() if f[1] == name)
        section = kernel.sections[index]
        end = base + offset - section.header[3]
        call = section.data[end-5:end]
        assert offset < size and call[0] == 0xe8
        assert base + offset + int.from_bytes(call[1:], 'little', signed=True) == addr
    if not replay:
        out.mkdir()
        files = component_files(out)
        snapshot = 'runtime/measure/host_contention.py'
        files[snapshot] = Path(snapshot)
        notes, = (s.data for s in kernel.sections if s.name == '.notes')
        (out / 'expected.notes').write_bytes(notes)
        files['expected.notes'] = out / 'expected.notes'
        leaf = source / 'fair' / SEGMENTS
        files.update({'pelt/component.json': leaf / 'component.json', 'pelt/version.o': leaf / 'original.o'})
        lib = tree / 'inputs/workloads/userland-data/root/usr/lib'
        perf = lib / 'linux-tools-6.8.0-151/perf'
        files.update(runtime_dependencies({'perf': perf}, ()))
        files['lib/x86_64-linux-gnu/libpython3.12.so.1.0'] = lib / 'x86_64-linux-gnu/libpython3.12.so.1.0'
        files.update({'perf': perf, 'lib/x86_64-linux-gnu/libslang.so.2': lib / 'x86_64-linux-gnu/libslang.so.2.3.3'})
        guest(out / 'work', out, tree / 'inputs/native.bzImage', files,
              Path(__file__).with_suffix('.sh').read_text(), 'guest', memory_mib=2048, retire_staging=True)
    check(out / 'guest', kernel.sections)


if __name__ == '__main__':
    if len(sys.argv) < 4 or sys.argv[4:] not in ([], ['--replay']):
        sys.exit('usage: arrival.py TREE SCHEDULER_RESULTS OUT [--replay]')
    main(*map(Path, sys.argv[1:4]), replay=bool(sys.argv[4:]))
