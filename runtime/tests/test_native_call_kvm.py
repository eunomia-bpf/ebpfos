"""Direct native calls share checked prototype contracts with typed callbacks."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_native_calls(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_NATIVE_CALL_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_NATIVE_CALL_INPUTS to the matched kernel build')
    inputs = Path(supplied)
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=list(map(str, argv)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == 0, commands[-1]

    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']
    driver = tmp_path / 'driver'
    run(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/native_call_check.c',
         library, '-lelf', '-lz', '-lzstd', '-o', driver])
    files = {'driver': driver, 'fixture.ko': inputs / 'module/native_call_fixture.ko'}
    for case in (*range(20), *range(22, 33)):
        obj = tmp_path / f'case-{case}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
             *includes, f'-DCASE={case}', '-c', ROOT / 'runtime/tests/native_call_entry.c',
             '-o', obj])
        files[obj.name] = obj
    # Every failed fixture is load-only. Native Linux source targets are never
    # executed by this test or the separate admission experiment.
    positive = (0, 1, 2, 3, 4, 9, 13, 14, 16, 26, 27, 28, 32)
    negative = (6, 7, 8, 10, 11, 12, 15, 17, 18, 19, 22, 23, 24, 25, 29, 30, 31)
    launch = '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\necho $? > /output/module.rc\n'
    for label, cases, flags in [('positive', positive, '--execute'),
                                ('negative', negative, ''), ('plain', (5,), '--plain')]:
        launch += f'/driver {flags} ' + ' '.join(f'/case-{n}.o' for n in cases)
        launch += f' > /output/{label}.csv 2> /output/{label}.log\necho $? > /output/{label}.rc\n'
        for n in range(len(cases)):
            launch += f'mv /output/control-{n}.verifier /output/{label}-{n}.verifier\n'
        if label == 'positive':
            for n in range(len(cases)):
                launch += f'mv /output/run-{n}.csv /output/positive-{n}.csv 2>/dev/null\n'
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, 'candidate',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'candidate' / (name + '.gz')).read_bytes()).decode()

    def rows(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    assert read('module.rc').strip() == '0', read('module.log')
    baseline = os.environ.get('EBPFOS_NATIVE_CALL_BASELINE') == '1'
    for label in ('positive', 'negative', 'plain'):
        assert read(label + '.rc').strip() == '0', read(label + '.log')
    loaded = [r['loaded'] for r in rows('positive.csv')]
    assert loaded == (['0', '0', '0', '0', '1', '0', '1', '0', '0', '0', '1', '0', '0'] if baseline else ['1'] * len(positive)), loaded
    for label, count in [('negative', len(negative)), ('plain', 1)]:
        result = rows(label + '.csv')
        assert len(result) == count and all(r['loaded'] == '0' for r in result), result
    oracle = rows('positive-4.csv')
    assert len(oracle) == 256
    if baseline:
        return
    assert rows('positive-0.csv') == oracle
    for n, case in enumerate(positive):
        data = rows(f'positive-{n}.csv')
        assert len(data) == 256
        for row in data:
            value = int(row['input'])
            if case in (1, 26, 28):
                expected = 41
            elif case == 2:
                small = (value & 255) - (256 if value & 128 else 0)
                expected = (small * 7 + ((value >> 5) & 65535) * 11) & 0xffffffff
            elif case in (3, 13, 27, 32):
                expected = 17
            elif case == 9:
                expected = 73 if value else 0
            elif case == 14:
                byte = (value ^ 0x80) & 255
                expected = (byte - (256 if byte & 128 else 0)) & 0xffffffff
            elif case == 16:
                expected = 9 if value & 1 else 0
            else:
                continue
            assert int(row['result']) == expected, (case, row, expected)
    for index in (0, 4):
        assert 'is not allowed' in read(f'negative-{index}.verifier')
    assert 'is not allowed' in read('plain-0.verifier')
    assert 'native prototype cannot transfer a modeled reference' in read('negative-5.verifier')
    for index in (6, 8):
        assert 'requires a complete memory contract' in read(f'negative-{index}.verifier')
    assert 'stack' in read('negative-7.verifier')
    assert 'lock-held target contract' in read('negative-10.verifier')
    assert 'native prototype cannot transfer a modeled reference' in read('negative-11.verifier')
    for index in range(12, 17):
        assert 'cannot call native code with modeled resources held' in read(f'negative-{index}.verifier')
    assert "relies on verifier option C" in read('positive-0.verifier')
    assert "relies on verifier option D" in read('positive-0.verifier')
