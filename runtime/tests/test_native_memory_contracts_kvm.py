"""Native provider verifier controls and compiler contract inference in KVM."""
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
def test_native_memory_contracts(request, tmp_path):
    supplied = os.environ.get('NATIVE_MEMORY_CONTRACT_INPUTS')
    if not supplied:
        pytest.skip('set NATIVE_MEMORY_CONTRACT_INPUTS to prepared provider modules')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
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
    files = {'driver': driver}
    for case in range(33):
        obj = tmp_path / f'case-{case}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, f'-DCASE={case}',
             '-c', ROOT / 'runtime/tests/native_memory_entry.c', '-o', obj])
        files[obj.name] = obj
    # Unsafe callers and unsupported provider bodies are always load-only.
    positive = (*range(4), 18, 19, 20, 24)
    negative = (*range(4, 18), 21, 22, 23, *range(25, 33))
    kernel_baseline = os.environ.get('NATIVE_MEMORY_KERNEL_BASELINE') == '1'
    asm_baseline = os.environ.get('NATIVE_MEMORY_ASM_BASELINE') == '1'
    for variant in ('before', 'after'):
        files['provider.ko'] = inputs / (variant + '-provider.ko')
        launch = '/bin/busybox insmod /provider.ko > /output/module.log 2>&1\necho $? > /output/module.rc\n'
        for group, cases, flags in [('positive', positive, '--execute'),
                                    ('negative', negative, ''), ('plain', (0,), '--plain')]:
            launch += f'/driver {flags} ' + ' '.join(f'/case-{case}.o' for case in cases)
            launch += f' > /output/{group}.csv 2> /output/{group}.log\necho $? > /output/{group}.rc\n'
            for index in range(len(cases)):
                launch += f'mv /output/control-{index}.verifier /output/{group}-{index}.verifier\n'
                if group == 'positive':
                    launch += f'mv /output/run-{index}.csv /output/positive-{index}.csv 2>/dev/null\n'
        memory = subprocess.check_output(['free', '-g'], text=True)
        (output / (variant + '-memory.txt')).write_text(memory)
        assert int(memory.splitlines()[1].split()[-1]) >= 6
        guest(tmp_path / variant, output, image.resolve(), files, launch, variant,
              memory_mib=2048, timeout_seconds=240, retire_staging=True)

        def read(name):
            return gzip.decompress((output / variant / (name + '.gz')).read_bytes()).decode()

        def rows(name):
            return list(csv.DictReader(io.StringIO(read(name))))

        assert read('module.rc').strip() == '0', read('module.log')
        for group in ('positive', 'negative', 'plain'):
            assert read(group + '.rc').strip() == '0', read(group + '.log')
        assert [row['loaded'] for row in rows('positive.csv')] == (
            ['1'] * len(positive) if variant == 'after' else ['0'] * 4 + ['1', '0', '0', '0'])
        for group in ('negative', 'plain'):
            data = rows(group + '.csv')
            expected = ['0'] * len(data)
            if kernel_baseline and group == 'negative':
                expected[13] = '1'  # Retain the observed load-only counterexample.
            if asm_baseline and group == 'negative' and variant == 'after':
                expected[15] = '1'
            assert [row['loaded'] for row in data] == expected
        if variant == 'before':
            assert 'requires a complete memory contract' in read('positive-0.verifier')
            continue
        for index in range(2, 10):
            assert 'requires a complete memory contract' in read(f'negative-{index}.verifier')
        assert 'requires a complete memory contract' in read('negative-11.verifier')
        assert 'requires a complete memory contract' in read('negative-12.verifier')
        if not kernel_baseline:
            assert 'scalar' in read('negative-13.verifier')
        assert 'native prototype cannot transfer a modeled reference' in read('negative-14.verifier')
        if not asm_baseline:
            assert 'requires a complete memory contract' in read('negative-15.verifier')
        assert 'requires a complete memory contract' in read('negative-16.verifier')
        for index in range(19, 25):
            assert 'requires a complete memory contract' in read(f'negative-{index}.verifier')
        for index, case in enumerate(positive):
            data = rows(f'positive-{index}.csv')
            assert len(data) == 256
            for row in data:
                value = int(row['input'])
                expected = (value + 11 if case == 24 else 43 if case == 19 else value ^ 0x55 if case == 20 else
                            [3, 5, 7, 11, 13, 17, 19, 23][value & 7] if case == 18 else
                            (value * 17 + 3, value ^ 0x55, value + 9, value & 255)[case])
                assert int(row['result']) == expected & 0xffffffff, (case, row)
        assert 'relies on verifier option C' in read('positive-0.verifier')
        assert 'relies on verifier option D' in read('positive-0.verifier')


@pytest.mark.guest
def test_native_reference_contract_inference(request, tmp_path):
    """Execute the production inference tool; no synthetic release body runs."""
    supplied = os.environ.get('NATIVE_REFERENCE_CONTRACT_INPUTS')
    tool = os.environ.get('NATIVE_REFERENCE_CONTRACT_TOOL')
    if not supplied or not tool:
        pytest.skip('set NATIVE_REFERENCE_CONTRACT_INPUTS and NATIVE_REFERENCE_CONTRACT_TOOL')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    expected = set(json.loads((inputs / 'expected-releases.json').read_text()))
    acquired = set(json.loads((inputs / 'expected-acquires.json').read_text()))
    nullable = set(json.loads((inputs / 'expected-nullable.json').read_text()))
    expected_contexts = json.loads((inputs / 'expected-contexts.json').read_text())
    files = {name: inputs / name for name in ('native.bc', 'image.o', 'base.def', 'contexts.json')}
    files['image.o'] = inputs / 'unapplied.o'
    files['infer'] = Path(tool)
    files['apply'] = Path(tool).with_name('apply-context-flags')
    files['contexts'] = Path(tool).with_name('native-context-contracts')
    files['empty-source.json'] = inputs / 'empty-source.json'
    launch = '/infer /native.bc /image.o /base.def /contexts.json /output/inferred.def /output/inferred.json > /output/infer.log 2>&1\necho $? > /output/infer.rc\n'
    launch += '/contexts /native.bc /image.o /output/inferred.def - /output/context.def /output/context.json /empty-source.json --effects=sleep > /output/contexts.log 2>&1\necho $? > /output/contexts.rc\n'
    launch += '/apply /image.o /output/context.json /output/applied.json > /output/apply.log 2>&1\necho $? > /output/apply.rc\n/bin/busybox cp /image.o /output/applied.o\n'
    launch += '/infer /native.bc /image.o /output/inferred.def /output/inferred.json /output/repeat.def /output/repeat.json > /output/repeat.log 2>&1\necho $? > /output/repeat.rc\n'
    launch += '/apply /image.o /output/repeat.json /output/repeated-applied.json > /output/repeated-apply.log 2>&1\necho $? > /output/repeated-apply.rc\n/bin/busybox cmp /image.o /output/applied.o > /output/compare.log 2>&1\necho $? > /output/compare.rc\n'
    launch += '/bin/busybox sed -e s/KF_ACQUIRE/1/g -e s/KF_RELEASE/2/g -e s/KF_RET_NULL/4/g -e s/KF_SLEEPABLE/32/g -e s/KF_RCU_PROTECTED/2048/g /output/inferred.def > /output/numeric.def\n'
    launch += '/infer /native.bc /image.o /output/numeric.def /contexts.json /output/numeric-repeat.def /output/numeric.json > /output/numeric.log 2>&1\necho $? > /output/numeric.rc\n'
    launch += '/contexts /native.bc /image.o /output/numeric-repeat.def - /output/numeric-context.def /output/numeric-context.json /empty-source.json --effects=sleep > /output/numeric-context.log 2>&1\necho $? > /output/numeric-context.rc\n'
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    guest(tmp_path / 'inference', output, image.resolve(), files, launch, 'inference',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'inference' / (name + '.gz')).read_bytes()).decode()

    for label in ('infer', 'repeat', 'contexts', 'apply', 'repeated-apply', 'compare', 'numeric', 'numeric-context'):
        assert read(label + '.rc').strip() == '0', read(label + '.log')
    expected_flags = {row['function']: row['after_flags'] for row in json.loads((inputs/'applied.json').read_text())['functions']}
    assert {row['function']: row['after_flags'] for row in json.loads(read('applied.json'))['functions']} == expected_flags
    assert all(row['before_flags'] == row['after_flags'] for row in json.loads(read('repeated-applied.json'))['functions'])
    report = json.loads(read('inferred.json'))
    repeat = json.loads(read('repeat.json'))
    assert {row['function'] for row in report['required_contexts'] if row.get('require_release')} == expected
    assert {row['function'] for row in report['required_contexts'] if row.get('require_acquire')} == acquired
    assert {row['function'] for row in report['required_contexts'] if row.get('require_ret_null')} == nullable
    contexts = {row['function']: {key: row.get(key) for key in ['require_sleepable', 'require_rcu_protected']
                                  if row.get(key)} for row in report['required_contexts']}
    assert all(contexts.get(name) == contract for name, contract in expected_contexts.items())
    assert {(row['stock_function'], row['native_function'], row['stock_flags']) for row in report['witnesses']} == {
        (row['stock_function'], row['native_function'], row['stock_flags'])
        for row in json.loads((inputs / 'inferred.json').read_text())['witnesses']}
    definition = read('inferred.def')
    assert {line.split('(', 1)[1].split(',', 1)[0] for line in definition.splitlines()
            if line.startswith('NATIVE_FUNCTION(') and 'KF_RELEASE' in line} == expected
    for flag, names in [('KF_ACQUIRE', acquired), ('KF_RET_NULL', nullable)]:
        assert {line.split('(', 1)[1].split(',', 1)[0] for line in definition.splitlines()
                if line.startswith('NATIVE_FUNCTION(') and flag in line} == names
    assert read('context.def') == definition
    numeric = json.loads(read('numeric.json'))
    assert read('numeric-repeat.def') == read('numeric.def')
    assert read('numeric-context.def') == read('numeric-repeat.def')
    for name, original in [('numeric.json', report), ('numeric-context.json', json.loads(read('context.json')))]:
        actual = json.loads(read(name))
        assert {row['function']: {key: value for key, value in row.items() if key.startswith('require_')}
                for row in actual['required_contexts']} == {
                    row['function']: {key: value for key, value in row.items() if key.startswith('require_')}
                    for row in original['required_contexts']}
    assert all(not row[key] for row in numeric['witnesses']
               for key in ['added_release', 'added_acquire', 'added_ret_null'])
    recorded = json.loads(read('context.json'))['required_contexts']
    assert {row['function'] for row in recorded if row.get('require_acquire')} == acquired
    assert {row['function'] for row in recorded if row.get('require_ret_null')} == nullable
    assert read('repeat.def') == definition
    assert repeat['required_contexts'] == report['required_contexts']
    assert all(not row[key] for row in repeat['witnesses']
               for key in ['added_release', 'added_acquire', 'added_ret_null'])
    assert {(row['stock_function'], row['native_function'], row['forwarder'])
            for row in repeat['witnesses']} == {
                (row['stock_function'], row['native_function'], row['forwarder'])
                for row in report['witnesses']}
    assert {row['stock_function']: row['reason'] for row in report['unmodeled']} == {
        row['stock_function']: row['reason'] for row in json.loads((inputs / 'inferred.json').read_text())['unmodeled']}
