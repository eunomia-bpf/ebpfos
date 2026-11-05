"""The production compiler selects E; native and BPF wait for the same producer."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import build, libbpf
from tests.compiler.btf import btf_types
from tools.kvm_guest import guest
from tools.eval.whole_image.runtime_scopes import record_runtime_scopes
from tools.eval.whole_image.subprograms import SUCCESS, source_name
from tools.common import run_recorded

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.function_check
@pytest.mark.guest
def test_default_scope_compiler(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'default-scope-compiler'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']
    commands = []

    def run(arguments, **options):
        result = subprocess.run(list(map(str, arguments)), capture_output=True, text=True, **options)
        commands.append(dict(argv=list(map(str, arguments)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'build.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result

    source = ROOT / 'runtime/measure/default_scope_source.bpf.c'
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-c', source, '-o', tmp_path / 'reference.o'], commands, output / 'build.json')
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-emit-llvm', '-c', source, '-o', tmp_path / 'source.bc'], commands, output / 'build.json')
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'reference.o'))
    units = build('whole_kernel/batch_units.cpp')
    run_recorded([units, '--input', tmp_path / 'source.bc', '--out', tmp_path / 'prepared', '--prepare', '--preserve-source-bodies'], commands, output / 'build.json', env=env)
    run_recorded([units, '--input', tmp_path / 'prepared/linked.bc', '--out', tmp_path / 'units', '--select-function=control', '--direct-call-closure'], commands, output / 'build.json', env=env)
    rows = list(csv.DictReader((tmp_path / 'units/functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in rows if row['function'] == 'control')
    unit = tmp_path / 'units' / (index + '.bc')
    manifest = tmp_path / 'records.tsv'
    manifest.write_text(''.join(f'{i}\t{name}\t{unit}\n' for i, name in enumerate(['control', 'wait_flag'])))
    records = [json.loads(line) for line in run_recorded([build('scope/arguments.cpp'), '--records', manifest], commands, output / 'build.json').stdout.splitlines()]
    assert [r['verifier_scope_enabled'] for r in records] == [['E', 'F'], ['E', 'F']]
    assert [r['verifier_scope_options'] for r in records] == [[], ['E']]
    run_recorded([build('whole_kernel/batch_driver.cpp'), '--input', unit, '--entry', 'control', '--btf', tmp_path / 'reference.o', '--out', tmp_path / 'driven.bc'], commands, output / 'build.json', env=env)
    run_recorded([build('tests/default_scope_entry.cpp'), tmp_path / 'driven.bc', tmp_path / 'plain.bc'], commands, output / 'build.json')
    files = {}
    for arm, bitcode in [('plain', 'plain.bc'), ('tagged', 'driven.bc')]:
        obj = tmp_path / (arm + '.o')
        run_recorded([build('whole_kernel/bpf_codegen.cpp'), tmp_path / bitcode, '-o', obj], commands, output / 'build.json', env=env)
        tags = [t['name'] for t in btf_types(obj).values() if t['kind'] == 17 and t['name'] == 'loop:kernel_protocol']
        assert bool(tags) == (arm == 'tagged')
        files[obj.name] = obj
    native = tmp_path / 'native.o'
    run_recorded(['cc', '-O2', '-DNATIVE_SOURCE', '-c', source, '-o', native], commands, output / 'build.json')
    loader = tmp_path / 'loader'
    run_recorded(['cc', '-O2', '-static', '-pthread', *includes, ROOT / 'runtime/measure/default_scope_load.c', native, library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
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
