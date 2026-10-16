#!/usr/bin/env python3
"""Build four scoped contract cases and retain one real KVM admission run."""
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
    for name in ['work', 'out', 'image-run', 'policy-run', 'baseline-run']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, data):
        (out/(name+'.gz')).write_bytes(gzip.compress(data))

    def run(label, args):
        args = list(map(str, args))
        r = subprocess.run(args, capture_output=True)
        pack(label+'.log', json.dumps(dict(argv=args, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
        r.check_returncode()

    try:
        for name in ['field_admission.cpp', 'field_controls.bpf.c', 'field_controls_run.py',
                     'manager_client.h', 'abi.h', 'view_manager.h']:
            pack(name, (HERE/name).read_bytes())
        files = {}
        for target, source in [('bzImage', a.image_run/'bzImage.gz'), ('field.o', a.policy_run/'field.o.gz'),
                               ('vma-types.h', a.policy_run/'vma-types.h.gz'),
                               ('view-manager.o', a.baseline_run/'pp-manager.o.gz')]:
            (work/target).write_bytes(gzip.decompress(source.read_bytes()))
            if target.endswith('.o'):
                files[target] = work/target
                pack(target, (work/target).read_bytes())
        for label, macro in [('short-layout', 'SHORT_LAYOUT'), ('forged-pointer', 'FORGED_POINTER'),
                              ('unchecked-null', 'UNCHECKED_NULL')]:
            run(label+'-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', '-I', work,
                                 '-DPP_FIELD_'+macro, '-c', HERE/'field_controls.bpf.c', '-o', work/(label+'.o')])
            files[label+'.o'] = work/(label+'.o')
            pack(label+'.o', (work/(label+'.o')).read_bytes())
        run('control-build', ['clang++-18', '-O2', '-static', '-std=c++17', '-I', ROOT/'kernel/tools/lib',
                              '-I', ROOT/'kernel/tools/include', HERE/'field_admission.cpp',
                              '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                              '-lelf', '-lz', '-lzstd', '-o', work/'field-admission'])
        files['field-admission'] = work/'field-admission'
        pack('field-admission', (work/'field-admission').read_bytes())
        sys.path.insert(0, str(ROOT/'experiments/rt-live'))
        from component_run import guest
        guest(work/'guests', out, work/'bzImage', files,
              '/field-admission > /output/field.csv 2> /output/control.log\necho $? > /output/control.rc\n', 'controls')
        assert gzip.decompress((out/'controls/control.rc.gz').read_bytes()).strip() == b'0'
        pack('inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
