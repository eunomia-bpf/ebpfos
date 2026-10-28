#!/usr/bin/env python3
"""Exercise retained-BTF and fresh-DWARF encoder orchestration on host inputs."""
import argparse
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('encoder', 'image', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location('relink', Path(__file__).with_name('relink_registered_image.py'))
    relink = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(relink)
    commands = []
    results = []

    def run(label, argv, expected=0):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True)
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(r.stdout + r.stderr))
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert r.returncode == expected, (label, r.returncode, r.stderr.decode())
        results.append(dict(case=label,expected_rc=expected,actual_rc=r.returncode,executed_original=False))

    expected = a.out / 'expected.btf'
    run('direct-encoder', [a.encoder, a.image, expected])
    wrapper = a.out / 'retained.py'
    wrapper.write_text(relink.storage_encoder_wrapper(a.encoder.resolve(),
        btf_source=a.image.resolve(), pahole=a.out / 'absent-dwarf-encoder'))
    target = a.out / 'retained.btf'
    run('retained-without-dwarf-tool', ['python3', '-P', wrapper,
        '--btf_encode_detached=' + str(target), 'absent-machine-dwarf.o'])
    assert target.read_bytes() == expected.read_bytes()
    stable = a.out / 'stable.py'
    stable.write_text(relink.storage_encoder_wrapper(a.encoder.resolve(), btf_source=target.resolve()))
    repeated = a.out / 'stable.btf'
    run('retained-repeat', ['python3', '-P', stable, '--btf_encode_detached=' + str(repeated)])
    assert repeated.read_bytes() == target.read_bytes()
    missing = a.out / 'missing.py'
    missing.write_text(relink.storage_encoder_wrapper(a.encoder.resolve(), btf_source=a.out / 'missing.btf'))
    bad = a.out / 'bad.btf'
    run('missing-retained-input', ['python3', '-P', missing, '--btf_encode_detached=' + str(bad)], 3)
    assert not bad.exists()
    # A failed DWARF encoder must not run allocation preparation or publish
    # a target. Fresh encoding retains its original error and input arguments.
    failing = a.out / 'failing-pahole'
    failing.write_text('#!/bin/sh\nexit 19\n')
    failing.chmod(0o755)
    fresh = a.out / 'fresh.py'
    fresh.write_text(relink.storage_encoder_wrapper(a.encoder.resolve(), pahole=failing))
    run('fresh-dwarf-failure', ['python3', '-P', fresh, '--btf_encode_detached=' + str(bad), 'input.o'], 19)
    assert not bad.exists()
    # Host receipts cover both original fresh preparation modes. These tools
    # only record orchestration arguments; they supply no BTF or load verdict.
    recorder = a.out / 'record-encoder'
    log = (a.out / 'fresh-argv.json').resolve()
    recorder.write_text('#!/usr/bin/python3\nimport json,sys\nfrom pathlib import Path\n'
        'Path(' + repr(str(log)) + ').write_text(json.dumps(sys.argv[1:]))\n')
    recorder.chmod(0o755)
    success = a.out / 'successful-pahole'
    success.write_text('#!/bin/sh\nexit 0\n')
    success.chmod(0o755)
    for typed in (False, True):
        fresh.write_text(relink.storage_encoder_wrapper(recorder.resolve(), pahole=success,
            typed_globals=typed))
        run('fresh-typed-' + str(int(typed)), ['python3', '-P', fresh,
            '--btf_encode_detached=' + str(bad), 'input.o'])
        assert json.loads(log.read_text()) == ['input.o', str(bad)] + (['--typed-storage'] if typed else [])
    # A partial extension request must fail before creating an image. Neither
    # a witness name nor detached BTF alone supplies the missing type graph.
    relinker = Path(__file__).with_name('relink_registered_image.py')
    invalid_image, invalid_raw = a.out / 'invalid-image', a.out / 'invalid-raw'
    base = ['python3', Path(__file__).resolve().parents[2]/'compiler.py', 'native-set', 'relink-registered-image', '--base', a.out / 'absent-base',
            '--source', a.out / 'absent-source', '--native-set', a.out / 'absent-set',
            '--output', invalid_image, '--raw', invalid_raw]
    for label, extra in (
        ('interface-source-only', ['--interface-btf', a.image]),
        ('interface-name-only', ['--interface-function', 'new_interface']),
        ('interface-without-retained', ['--interface-btf', a.image,
                                        '--interface-function', 'new_interface']),
    ):
        run(label, base + extra, 2)
        assert not invalid_image.exists() and not invalid_raw.exists()
    (a.out / 'summary.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results))
