#!/usr/bin/env python3
"""Run export-order and refusal controls against an old or new retained image."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image-run', 'baseline-run', 'export-run']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--legacy', action='store_true')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, data):
        (out/(name+'.gz')).write_bytes(gzip.compress(data))

    try:
        for name in ['exports_controls_run.py', 'exports_control.cpp', 'export_views.h', 'manager_client.h', 'abi.h', 'view_manager.h']:
            pack(name, (HERE/name).read_bytes())
        files = {}
        for target, source in [('bzImage', a.image_run/'bzImage.gz'), ('deny.o', a.baseline_run/'deny.o.gz'),
                               ('allow.o', a.baseline_run/'allow.o.gz'), ('shared-export.o', a.export_run/'shared-export.o.gz'),
                               ('view-manager.o', a.baseline_run/'pp-manager.o.gz')]:
            (work/target).write_bytes(gzip.decompress(source.read_bytes()))
            if target.endswith('.o'):
                files[target] = work/target
                pack(target, (work/target).read_bytes())
        command = list(map(str, ['clang++-18', '-O2', '-static', '-std=c++17', '-I', ROOT/'kernel/tools/lib',
                                 '-I', ROOT/'kernel/tools/include', HERE/'exports_control.cpp',
                                 '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                                 '-lelf', '-lz', '-lzstd', '-o', work/'exports-control']))
        r = subprocess.run(command, capture_output=True)
        pack('control-build.log', json.dumps(dict(argv=command, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
        r.check_returncode()
        files['exports-control'] = work/'exports-control'
        pack('exports-control', (work/'exports-control').read_bytes())
        sys.path.insert(0, str(ROOT/'experiments/rt-live'))
        from component_run import guest
        mode = 'legacy' if a.legacy else 'resolved'
        guest(work/'guests', out, work/'bzImage', files,
              'mkdir /file-store\nmount -t ramfs ramfs /file-store\n'
              f'/exports-control {mode} > /output/exports.csv 2> /output/control.log\necho $? > /output/control.rc\n', mode)
        assert gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip() == b'0'
        pack('inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
