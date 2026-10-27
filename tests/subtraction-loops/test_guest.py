#!/usr/bin/env python3
"""Only tk_xtime_add: stock admission and a separate native-state oracle."""
import argparse
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--build', type=Path, required=True,
        help='Prepared native, control, loader, loader-statistics, baseline/program.o, '
             'integrated-body/program.o and integrated-execution/program.o')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    build, out = args.build.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    spec = importlib.util.spec_from_file_location('transport', ROOT/
        'experiments/proto/archive/native-abi/koperation-instructions/run.py')
    transport = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transport)
    for name in ('native', 'canonical', 'compiled'):
        (out/name).mkdir()
    reference = transport.linux_guest(out/'native', CANONICAL/'image.bzImage',
        {'native': build/'native'}, '/native > /native.log\nstatus=$?\n'
        '/bin/busybox cat /native.log\n/bin/busybox test "$status" = 0',
        append='loglevel=0', cpus=4)
    files = {'loader': build/'loader', 'statistics': build/'loader-statistics',
        'baseline.o': build/'baseline/program.o',
        'fixed.o': build/'integrated-body/program.o',
        'execution.o': build/'integrated-execution/program.o'}
    launch = ''
    for name in ('baseline', 'fixed', 'execution'):
        loader = 'statistics' if name == 'execution' else 'loader'
        launch += f'/{loader} /{name}.o /{name}.log > /{name}-output.log 2>&1\n'
        launch += f'/bin/busybox cp /{name}.log.verifier /{name}-verifier.log\n'
        launch += f'/bin/busybox cp /{name}.log.json /{name}-meta.log\n'
    transport.linux_guest(out/'canonical', CANONICAL/'image.bzImage', files,
                          launch, append='loglevel=0', cpus=4)
    loads = {}
    with tarfile.open(out/'canonical/guest-logs.tar.gz') as archive:
        for name in ('baseline', 'fixed', 'execution'):
            loads[name] = json.loads(archive.extractfile(name+'-meta.log').read())
        assert loads['baseline']['rc'] != 0
        assert 'infinite loop detected' in archive.extractfile('baseline-verifier.log').read().decode()
        assert loads['fixed']['rc'] == loads['execution']['rc'] == 0
        assert loads['fixed']['global_functions'] > 0
    actual = transport.linux_guest(out/'compiled', args.image.resolve(),
        {'control': build/'control', 'execution.o': files['execution.o']},
        '/control /execution.o > /control.log\nstatus=$?\n/bin/busybox cat /control.log\n'
        '/bin/busybox test "$status" = 0', append='loglevel=0', cpus=4)
    def rows(text):
        return [line.strip() for line in text.splitlines() if line.startswith('SUB case=')]
    expected, observed = rows(reference), rows(actual)
    assert len(expected) == 256 and observed == expected
    summary = dict(function='tk_xtime_add', vcpus=4, differential_cases=256,
        mismatches=0, whole_state_bytes=640, scoped_original_gain=1, wk_gain=None,
        stock_verifier_rules_or_limits_changed=False, whole_image_run_launched=False,
        loads=loads, native_image=str(CANONICAL/'image.bzImage'),
        compiled_image=str(args.image.resolve()),
        compiled_image_sha256=hashlib.sha256(args.image.read_bytes()).hexdigest())
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
