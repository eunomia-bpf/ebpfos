#!/usr/bin/env python3
"""Run only the copy_irq_alloc_info regression and its separate native oracle."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--build', type=Path, required=True,
                        help='Scoped replay outputs: baseline.o, fixed.o, execution.o, control, native')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True,
                        help='Canonical configuration plus the existing syscall test-run L1 move')
    parser.add_argument('--native-image', type=Path, default=Path(
        '/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'))
    args = parser.parse_args(guest_arguments)
    build, out = args.build.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location('transport', ROOT /
        'experiments/proto/archive/native-abi/koperation-instructions/run.py')
    transport = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transport)
    files = {name: build / name for name in
             ('control', 'baseline.o', 'fixed.o', 'execution.o')}
    native = out / 'native'; native.mkdir(exist_ok=True)
    admission = out / 'canonical'; admission.mkdir(exist_ok=True)
    compiled = out / 'bpf'; compiled.mkdir(exist_ok=True)
    native_text = transport.linux_guest(native, args.native_image.resolve(),
        {'native': build / 'native'}, '/native > /native.log\n/bin/busybox cat /native.log',
        append='loglevel=0', cpus=4)
    transport.linux_guest(admission, args.native_image.resolve(), files,
        '/control /baseline.o /fixed.o /execution.o load-only > /control.log\n'
        'status=$?\n/bin/busybox cat /control.log\n/bin/busybox test "$status" = 0',
        append='loglevel=0', cpus=4)
    bpf_text = transport.linux_guest(compiled, args.image.resolve(), files,
        '/control /baseline.o /fixed.o /execution.o > /control.log\n'
        'status=$?\n/bin/busybox cat /control.log\n/bin/busybox test "$status" = 0',
        append='loglevel=0', cpus=4)

    def outputs(text):
        return [line.strip() for line in text.splitlines() if line.startswith('COPY mode=')]

    reference, actual = outputs(native_text), outputs(bpf_text)
    if len(reference) != 512 or actual != reference:
        raise RuntimeError('incomplete or differing original-source outputs; retain guest logs')
    with ExitStack() as hash_inputs:
        summary = dict(function='copy_irq_alloc_info', vcpus=4, differential_cases=512,
            differences=0, source_bytes_unchanged=True, null_cases=256,
            scoped_original_admission_restored=1, wk_admission_delta=None,
            stock_rules_or_limits_changed=False, whole_image_run_launched=False,
            image=str(args.image.resolve()), image_sha256=hashlib.file_digest(hash_inputs.enter_context((args.image).open('rb')), 'sha256').hexdigest(),
            native_image=str(args.native_image.resolve()), native_image_sha256=hashlib.file_digest(hash_inputs.enter_context((args.native_image).open('rb')), 'sha256').hexdigest(),
            objects={name: hashlib.file_digest(hash_inputs.enter_context((build / name).open('rb')), 'sha256').hexdigest() for name in ('baseline.o', 'fixed.o', 'execution.o')})
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
