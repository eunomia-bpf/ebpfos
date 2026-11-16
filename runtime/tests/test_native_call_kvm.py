"""Direct native calls share checked prototype contracts with typed callbacks."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_variadic_static_trampoline_load(request, tmp_path):
    """Normal-load distinct physical arities of one mutable native trampoline.

    The trampoline is never executed: this isolates import/model preparation
    from unrelated native-sequence instructions in a Linux caller's body.
    """
    from concurrent.futures import ThreadPoolExecutor
    from tools import toolchain
    from runtime.link.image import prepare
    from runtime.link.pipeline import emit
    from tools.aot.export import export_units, csv_rows
    supplied = os.environ.get('EBPFOS_IMAGE_LINK_TREE')
    if not supplied:
        pytest.skip('set EBPFOS_IMAGE_LINK_TREE to the shared persistent tree')
    tree = Path(supplied)
    output = request.config.getoption('--guest-results')/'variadic-trampoline'
    output.mkdir(parents=True, exist_ok=True)
    source, unit, obj = (output/name for name in ('source.c', 'source.bc', 'program.o'))
    source.write_text('extern void __SCT__WARN_trap(void *, ...) '
        '__attribute__((section(".ksyms")));\n'
        '__attribute__((section("component/variadic_entry"))) int variadic_entry(void) {\n'
        ' __SCT__WARN_trap((void *)0, 7);\n'
        ' __SCT__WARN_trap((void *)0, 9, 11);\n return 17;\n}\n'
        'char LICENSE[] __attribute__((section("license"))) = "GPL";\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm',
                    '-c', source, '-o', unit], check=True)
    emit(output, unit, obj, codegen=tree/'compiler/bpf-codegen')
    package = output/'package'
    prepare([dict(object=str(obj), program='variadic_entry', target='variadic_entry', tier='auto')],
            package)
    files = {name: Path(path) for name, path in
             json.loads((package/'files.json').read_text()).items()}

    def load(image):
        raw = output/image
        args = SimpleNamespace(run=raw, driver=tree/'inputs/exporter/image_export',
            kernel_image=tree/('inputs/'+image+'.bzImage'), verify_only=True,
            load_jobs=1, load_cpu_seconds=1, memory_mib=2048, cpus=4, timeout_seconds=120)
        raw.mkdir(parents=True, exist_ok=True)
        assert export_units(files, args) == 0
        rows = list(csv_rows(raw/'run/objects/loads.csv.gz'))
        assert len(rows) == 1 and rows[0]['tier'] == 'verified', rows
        assert rows[0]['verified_error'] == rows[0]['load_error'] == '0'

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(load, ('native', 'aot')))


@pytest.mark.guest
def test_source_address_atomics(request, tmp_path):
    """Normal-load scalar native addresses; execute exact-width unaligned CAS."""
    _source_address_controls(request, tmp_path, 'atomics')


@pytest.mark.guest
def test_native_source_stack(request, tmp_path):
    """Variable native frame accesses lose slot facts; ordinary BPF stays checked."""
    _source_address_controls(request, tmp_path, 'stack')


def _source_address_controls(request, tmp_path, kind):
    from concurrent.futures import ThreadPoolExecutor
    from tools import toolchain
    tree = Path(os.environ['EBPFOS_IMAGE_LINK_TREE'])
    work = tree/('inputs/source-address-'+kind)
    work.mkdir(parents=True, exist_ok=True)
    driver = toolchain.path('native-call-check')
    library = libbpf()
    includes = ['-I'+str(library.parent.parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']

    def build(case):
        obj = work/f'case-{case}.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                        *includes, f'-DCASE={case}', '-c',
                        ROOT/'runtime/tests/native_call_entry.c', '-o', obj], check=True)
        return obj

    with ThreadPoolExecutor(max_workers=2) as pool:
        objects = list(pool.map(build, (33, 34) if kind == 'atomics' else (35, 36)))
    files = {'driver': driver, **{obj.name: obj for obj in objects}}
    baseline = os.environ.get('PERF_SOURCE_BASELINE') == '1'
    execute = '' if baseline else '--execute '
    command = '/driver '+execute+' '.join('/'+obj.name for obj in objects)
    launch = command+' > /output/loads.csv 2> /output/load.log\necho $? > /output/driver.rc\n'
    output = request.config.getoption('--guest-results')
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'),
          files, launch, 'source-address-'+kind, cpus=4, memory_mib=2048,
          timeout_seconds=120, retire_staging=True)
    run = output/('source-address-'+kind)
    def read(name):
        return gzip.decompress((run/(name+'.gz')).read_bytes()).decode()
    assert read('driver.rc').strip() == '0', read('load.log')
    rows = list(csv.DictReader(io.StringIO(read('loads.csv'))))
    assert len(rows) == 2
    for index, row in enumerate(rows):
        if baseline or (kind == 'stack' and index == 1):
            reason = ('misaligned' if kind == 'atomics' else
                      'invalid unbounded variable-offset write')
            assert row['loaded'] == '0' and reason in read(f'control-{index}.verifier'), row
        else:
            assert row['loaded'] == '1' and row['runs'] == '256', row
            values = list(csv.DictReader(io.StringIO(read(f'run-{index}.csv'))))
            assert len(values) == 256 and all(value['result'] == '17' for value in values)


@pytest.mark.guest
def test_native_calls(request, tmp_path, *, supplied=None, native_call_baseline=None):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if not supplied:
        pytest.skip('set EBPFOS_NATIVE_CALL_INPUTS to the matched kernel build')
    inputs = Path(supplied)
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = run_logged(argv, check=False, newline='\n', commands=commands, record=output / 'commands.json', record_output=True, text=True)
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
    baseline = native_call_baseline == '1'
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
    assert 'stack' in read('negative-7.verifier')
    assert 'lock-held target contract' in read('negative-10.verifier')
    assert 'native prototype cannot transfer a modeled reference' in read('negative-11.verifier')
    for index in range(12, 17):
        assert 'cannot call native code with modeled resources held' in read(f'negative-{index}.verifier')
    assert "relies on verifier option C" in read('positive-0.verifier')
    assert "relies on verifier option D" in read('positive-0.verifier')
