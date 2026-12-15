# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the timeout computation and its callers on one loopback connection."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

from runtime.tests.fixtures.safety_policy import component_files
from tools.aot.elf import ELF
from tools.eval.workloads.applications import runtime_dependencies
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent


def run(tree, timers, cubic, perf, slang, out, direct):
    out.mkdir()
    files = component_files(out)
    for name in ('work', 'info'):
        files[name] = out / name
        subprocess.run(['cc', '-O2', '-static', '-Wall', '-Werror', HERE / (name + '.c'),
                        '-o', files[name]], check=True)
    for name, obj in [('rate', timers), ('readers', cubic)]:
        cfg = HERE / (name + '.json')
        image = ELF(obj, machine=247)
        assert not any(s.name == '.bpf.native' and s.data for s in image.sections)
        code = {s.name: s.data for s in image.sections if s.data and s.header[2] & 4}
        expected = {'component/' + k for k in json.loads(cfg.read_text())['entry_points']}
        assert code.keys() == expected | ({'.text'} if name == 'rate' else set())
        calls = [(k, i // 8, data[i+1] >> 4) for k, data in code.items()
                 for i in range(0, len(data), 8) if data[i] == 0x85]
        assert calls == ([('component/retransmits_timed_out', 20, 1)] if name == 'rate' else [])
        if name == 'rate':
            target, = set(json.loads(cfg.read_text())['members']) - {
                'tcp_rate_skb_sent', 'retransmits_timed_out'}
            section, = [i for i, s in enumerate(image.sections)
                        if s.name == '.relcomponent/retransmits_timed_out']
            (offset, info), = image.relocation_entries(section)
            assert offset == 20 * 8 and info & 0xffffffff == 10
            symbol, = [(n, sec, start, size) for i, n, sec, start, size in image.functions()
                       if i == info >> 32]
            assert symbol[0] == target and image.sections[symbol[1]].name == '.text'
            assert symbol[2:] == (0, len(code['.text']))
        files[name + '/component.json'] = cfg
        files[name + '/version.o'] = obj
    files.update(runtime_dependencies({'perf': perf}, ()))
    files.update({'perf': perf, 'lib/x86_64-linux-gnu/libslang.so.2': slang,
                  'exercise': HERE / 'exercise.sh'})
    if direct:
        (out / 'direct').write_text(direct + '\n')
        files['direct'] = out / 'direct'
    (out / 'inputs.json').write_text(json.dumps({k: str(v) for k, v in files.items()}, indent=2))
    guest(out / 'staging', out, tree / 'inputs/native.bzImage', files,
          (HERE / 'launch.sh').read_text(), 'guest', memory_mib=1024,
          retire_staging=True)
    assert int(gzip.open(out / 'guest/launch.rc.gz').read()) == 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('tree', 'timers', 'cubic', 'perf', 'slang', 'out'):
        parser.add_argument(arg, type=lambda path: Path(path).resolve())
    parser.add_argument('--direct', choices=('global', 'cgroup'),
                        help='observe direct timer expiry with the selected publication scope')
    run(**vars(parser.parse_args()))
