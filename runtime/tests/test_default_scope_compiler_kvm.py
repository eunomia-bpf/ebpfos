"""The production compiler selects E; native and BPF wait for the same producer."""
from tools import toolchain
import csv
import gzip
import io
import json
import os
from pathlib import Path

import pytest

from runtime.tests.fixtures.safety_policy import (
    build_driver, check_loop_progress, load_objects, loop_declarations, profile_inputs,
)
from tests.toolchain import libbpf
from tools.aot.elf import ELF
from tools.kvm_guest import guest
from tools.eval.whole_image.runtime_scopes import record_runtime_scopes
from tools.eval.whole_image.subprograms import SUCCESS, source_name
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.function_check
@pytest.mark.guest
def test_default_scope_compiler(request, tmp_path):
    image, output, run = profile_inputs(request, 'default-scope-compiler')
    driver, includes = build_driver(tmp_path, run)
    library = libbpf()
    commands = []

    source = ROOT / 'runtime/measure/default_scope_source.bpf.c'
    run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-c', source, '-o', tmp_path / 'reference.o'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-emit-llvm', '-c', source, '-o', tmp_path / 'source.bc'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'reference.o'))
    units = toolchain.path('test-whole_kernel-batch_units')
    run_logged([units, '--input', tmp_path / 'source.bc', '--out', tmp_path / 'prepared', '--prepare', '--preserve-source-bodies'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_logged([units, '--input', tmp_path / 'prepared/linked.bc', '--out', tmp_path / 'units', '--select-function=control', '--direct-call-closure'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    rows = list(csv.DictReader((tmp_path / 'units/functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in rows if row['function'] == 'control')
    unit = tmp_path / 'units' / (index + '.bc')
    manifest = tmp_path / 'records.tsv'
    manifest.write_text(''.join(f'{i}\t{name}\t{unit}\n' for i, name in enumerate(['control', 'wait_flag'])))
    records = [json.loads(line) for line in run_logged([toolchain.path('test-scope-arguments'), '--records', manifest], commands=commands, record=output / 'build.json', record_output=True, text=True).stdout.splitlines()]
    assert [r['verifier_scope_enabled'] for r in records] == [['E', 'F'], ['E', 'F']]
    assert [r['verifier_scope_options'] for r in records] == [[], ['E']]
    run_logged([toolchain.path('test-whole_kernel-batch_driver'), '--input', unit, '--entry', 'control', '--btf', tmp_path / 'reference.o', '--out', tmp_path / 'driven.bc'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_logged([toolchain.path('test-tests-default_scope_entry'), tmp_path / 'driven.bc', tmp_path / 'plain.bc'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    files = {}
    code = {}
    for arm, bitcode in [('plain', 'plain.bc'), ('tagged', 'driven.bc')]:
        obj = tmp_path / (arm + '.o')
        run_logged([toolchain.path('test-whole_kernel-bpf_codegen'), tmp_path / bitcode, '-o', obj], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
        expected = [('wait_flag', 'loop:kernel_protocol')] if arm == 'tagged' else []
        assert loop_declarations(obj) == expected
        code[arm] = {s.name: s.data for s in ELF(obj, machine=247).sections
                     if s.name in ('syscall', '.text')}
        files[obj.name] = obj
    assert code['plain'] == code['tagged']
    assert all(code['plain'].get(section) for section in ('syscall', '.text'))
    check_loop_admission(tmp_path, image, output, {**files, 'driver': driver})

    native = tmp_path / 'native.o'
    run_logged(['cc', '-O2', '-DNATIVE_SOURCE', '-c', source, '-o', native], commands=commands, record=output / 'build.json', record_output=True, text=True)
    loader = tmp_path / 'loader'
    run_logged(['cc', '-O2', '-static', '-pthread', *includes, ROOT / 'runtime/measure/default_scope_load.c', native, library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    files['loader'] = loader
    launch = ('if [ -r /sys/module/kernel/parameters/ebpfos_verifier_ablation ]; then\n'
              ' /bin/busybox cat /sys/module/kernel/parameters/ebpfos_verifier_ablation'
              ' > /output/verifier-ablation\nfi\n'
              '/loader > /output/results.csv 2> /output/loader.log\necho $? > /output/status\n')
    guest(tmp_path / 'guest', output, image.resolve(), files, launch,
          'run', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    assert gzip.decompress((output / 'run/status.gz').read_bytes()).strip() == b'0'
    diagnostic = output / 'run/verifier-ablation.gz'
    if diagnostic.is_file():
        assert gzip.decompress(diagnostic.read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((output / 'run/results.csv.gz').read_bytes()).decode())))
    assert [(r['case'], r['loaded'], r['return_value']) for r in rows] == [('plain', '0', '0'), ('native', '1', '7'), ('tagged', '1', '7')]
    log = gzip.decompress((output / 'run/tagged.verifier.gz').read_bytes()).decode()
    scope = dict(function='wait_flag', verifier_scope_options=['E'])
    record_runtime_scopes(scope, log)
    assert scope['function_verifier_scope_options'].get('wait_flag') == ['E']
    assert not scope['scope_runtime_unmapped']

    caller = dict(function='control', verifier_scope_options=records[0]['scope_unit_options'],
                  scope_unit_members=records[0]['scope_unit_members'],
                  scope_metadata_complete=records[0]['scope_unit_complete'],
                  admitted=any(source_name(m[2]) == 'control' for m in SUCCESS.finditer(log)))
    record_runtime_scopes(caller, log)
    assert caller['admitted'] and caller['verifier_scope_options'] == ['E']
    assert caller['scope_own_runtime_options'] == []
    assert caller['verifier_tier_complete']


def check_loop_admission(tmp_path, image, output, files):
    # The producer runs only in the execution guest. Here the verifier must
    # distinguish the callee's declaration from implicit component progress.
    for label, component in [('ordinary', False), ('component', True)]:
        profiles = load_objects(tmp_path, image, output, files, ['plain', 'tagged'],
                                label, component=component)
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                progress = policy == 'livepatch' and (component or name == 'tagged')
                check_loop_progress(row, log, bounded=False, progress=progress)
                scope = dict(function='wait_flag')
                record_runtime_scopes(scope, log)
                assert not scope['scope_runtime_unmapped']
                uses = scope['function_verifier_scope_options']
                owners = {fn for fn, options in uses.items() if 'E' in options}
                assert owners == ({'wait_flag'} if progress else set()), uses
