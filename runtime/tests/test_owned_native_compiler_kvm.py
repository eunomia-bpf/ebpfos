"""Load compiler-tagged scalar writes through actual kernel-BTF pointers."""
import csv
import gzip
import io
import json
import os
import shlex
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import build, libbpf
from tests.compiler.btf import btf_types
from tools.kvm_guest import guest
from tools.common import run_recorded

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_owned_native_compiler(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    source_btf = os.environ.get('BPF_OWNED_SOURCE_BTF')
    kernel_build = os.environ.get('BPF_OWNED_KERNEL_BUILD')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    if not source_btf or not kernel_build:
        pytest.skip('set BPF_OWNED_SOURCE_BTF and BPF_OWNED_KERNEL_BUILD for the configured kernel')
    output = output / 'owned-native-compiler'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'),
                '-I/usr/include/x86_64-linux-gnu']
    commands = []

    def run(arguments, **options):
        result = subprocess.run(list(map(str, arguments)), capture_output=True, text=True, **options)
        commands.append(dict(argv=list(map(str, arguments)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'build.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result

    saved = (Path(kernel_build) / 'arch/x86/kernel/.process_64.o.cmd').read_text().splitlines()[0]
    compiler = shlex.split(saved.split(':=', 1)[1].split(' ; ', 1)[0])
    compiler[-1] = str(ROOT / 'runtime/measure/owned_native_source.bpf.c')
    compiler = [('-Wp,-MMD,' + str(tmp_path / 'source.d')) if arg.startswith('-Wp,-MMD,') else arg for arg in compiler]
    compiler.insert(1, '-emit-llvm')
    env = dict(os.environ, EBPFOS_TYPE_BTF=source_btf)
    units = build('whole_kernel/batch_units.cpp')
    types_plugin = build('btf_type_pass.cpp', plugin=True)
    assembly_plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    typed_cases = {}
    for case in range(3):
        folder = tmp_path / f'case-{case}'
        folder.mkdir()
        arguments = list(compiler)
        arguments[arguments.index('-o') + 1] = str(folder / 'source.bc')
        run_recorded([*arguments, '-DCASE=' + str(case)], commands, output / 'build.json', cwd=kernel_build)
        run_recorded([units, '--input', folder / 'source.bc', '--out', folder / 'prepared', '--prepare', '--preserve-source-bodies'], commands, output / 'build.json', env=env)
        run_recorded([units, '--input', folder / 'prepared/linked.bc', '--out', folder / 'units', '--select-function=writer'], commands, output / 'build.json', env=env)
        inventory = list(csv.DictReader((folder / 'units/functions-0.tsv').open(), delimiter='\t'))
        index = next(row['id'] for row in inventory if row['function'] == 'writer')
        run_recorded(['opt-18', '-load-pass-plugin=' + str(assembly_plugin), '-passes=p-x86-lower,verify', folder / 'units' / (index + '.bc'), '-o', folder / 'lowered.bc'], commands, output / 'build.json', env=env)
        typed_cases[case] = folder / 'typed.bc'
        run_recorded(['opt-18', '-load-pass-plugin=' + str(types_plugin), '-passes=ebpfos-btf-object-types,verify', folder / 'lowered.bc', '-o', typed_cases[case]], commands, output / 'build.json', env=env)
    harness = build('tests/owned_native_entry.cpp')
    codegen = build('whole_kernel/bpf_codegen.cpp')
    files = {}
    for arm, case, tag in [('plain', 0, 0), ('tagged', 0, 1), ('pointer', 1, 1),
                           ('bounds', 2, 1), ('layout', 0, 2)]:
        bitcode, obj = tmp_path / (arm + '.bc'), tmp_path / (arm + '.o')
        run_recorded([harness, typed_cases[case], bitcode, tag], commands, output / 'build.json')
        run_recorded([codegen, bitcode, '-o', obj], commands, output / 'build.json', env=env)
        types = btf_types(obj)
        tagged = any(t['kind'] == 17 and t['name'] == 'owned_type:component'
                     and types[t['target']]['name'] == 'task_struct' for t in types.values())
        assert tagged == bool(tag), arm
        files[obj.name] = obj
    binder = tmp_path / 'field.o'
    run_recorded(['cc', '-O2', *includes, '-c', ROOT / 'tools/componentizer/idioms/field_authority.c', '-o', binder], commands, output / 'build.json')
    loader = tmp_path / 'loader'
    run_recorded(['clang++-18', '-std=c++17', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_native_load.cpp', binder, library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files['loader'] = loader
    guest(tmp_path / 'guest', output, image.resolve(), files,
          '/loader > /output/results.csv 2> /output/loader.log\necho $? > /output/result\n',
          'run', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    assert gzip.decompress((output / 'run/result.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 5 and all(row['loaded'] == row['expected'] for row in rows), rows
