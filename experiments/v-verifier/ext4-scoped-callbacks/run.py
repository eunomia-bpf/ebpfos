# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the same ext4 component under three publication scopes."""
import gzip
import json
from pathlib import Path
import subprocess
import sys

from runtime.tests.fixtures.safety_policy import component_files
from tools.aot.elf import ELF
from tools.eval.workloads.applications import runtime_dependencies
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent


def run(tree, obj, perf, slang, out, scope):
    assert scope in ("pid", "global", "cgroup")
    out.mkdir()
    config = HERE / 'config.json'
    names = json.loads(config.read_text())['entry_points']
    image = ELF(obj, machine=247)
    assert not any(s.name == '.bpf.native' and s.data for s in image.sections)
    for name in names:
        code, = (s.data for s in image.sections if s.name == 'component/' + name)
        calls = [(code[i+1] >> 4, int.from_bytes(code[i+4:i+8], 'little'))
                 for i in range(0, len(code), 8) if code[i] == 0x85]
        assert calls == ([(4, 71451)] if name == 'ext4_buffer_uptodate' else [])
        print(name, len(code) // 8, calls, flush=True)

    subprocess.run(['cc', '-O2', '-static', '-Wall', '-Werror', HERE / 'work.c',
                    '-o', out / 'work'], check=True)
    subprocess.run(['cc', '-O2', '-static', '-Wall', '-Werror', HERE / 'info.c',
                    '-o', out / 'info'], check=True)
    files = component_files(out)
    files['info'] = out / 'info'
    files.update(runtime_dependencies({'perf': perf}, ()))
    files.update({'perf': perf, 'lib/x86_64-linux-gnu/libslang.so.2': slang,
                  'readers/version.o': obj, 'readers/component.json': config,
                  'exercise': HERE / 'exercise.sh', 'work': out / 'work'})
    disk = tree / 'inputs/workloads/compilation/workload-data.ext4'
    before = disk.stat()
    args = ['-drive', 'if=virtio,format=raw,snapshot=on,file=' + str(disk)]
    (out / 'inputs.json').write_text(json.dumps(dict(args=args, size=before.st_size,
        mtime=before.st_mtime_ns, files={k: str(v) for k, v in files.items()}), indent=2))
    guest(out / 'staging', out, tree / 'inputs/native.bzImage', files,
          'scope=' + scope + '\n' + (HERE / 'launch.sh').read_text(), 'guest', memory_mib=4096,
          extra_qemu_args=args, retire_staging=True)
    after = disk.stat()
    assert (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
    assert int(gzip.open(out / 'guest/launch.rc.gz').read()) == 0


if __name__ == '__main__':
    run(*(Path(arg).resolve() for arg in sys.argv[1:-1]), sys.argv[-1])
