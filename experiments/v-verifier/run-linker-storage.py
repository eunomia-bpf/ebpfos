#!/usr/bin/env python3
"""KVM linker-storage compiler fixture; no Linux source coverage."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from closure_fixture_kvm import run_guest

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
IDIOMS = ROOT / 'tools/componentizer/idioms'


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('canonical', 'image', 'lower', 'abi-plugin', 'closure-tool', 'out', 'build'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    canonical, image, lower, abi, selector, out, build = (getattr(args, name).resolve()
        for name in ('canonical', 'image', 'lower', 'abi_plugin', 'closure_tool', 'out', 'build'))
    out.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv):
        argv = list(map(str, argv))
        entry = {'label': label, 'argv': argv}
        commands.append(entry)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        with (out / (label + '.log')).open('w') as log:
            status = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        entry['returncode'] = status
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if status:
            raise subprocess.CalledProcessError(status, argv)

    source = IDIOMS / 'linker-storage-fixture.c'
    script = IDIOMS / 'linker-storage-fixture.lds'
    command('native', ['clang-18', '-O2', '-g', '-static', '-fuse-ld=lld', '-DNATIVE_ORACLE',
        HERE / 'linker_storage_driver.c', source, '-Wl,-T,' + str(script),
        '-Wl,-Map,' + str(build / 'native.map'), '-o', build / 'oracle'])
    command('source-ir', ['clang-18', '-O2', '-g', '-fPIC', '-emit-llvm', '-c', source,
        '-o', build / 'region.bc'])
    command('driver-ir', ['clang-18', '-O2', '-g', '-fPIC', '-emit-llvm', '-c',
        HERE / 'linker_storage_driver.c', '-o', build / 'driver.bc'])
    command('link-ir', ['llvm-link-18', build / 'region.bc', build / 'driver.bc', '-o', build / 'source.bc'])
    command('lower-storage', [lower, build / 'source.bc', build / 'oracle', build / 'native.map',
        build / 'lowered.bc', out / 'bindings.json'])
    bindings = json.loads((out / 'bindings.json').read_text())['bindings']
    assert {b['symbol']: b['offset'] for b in bindings} == {
        'fixture_begin': 0, 'fixture_mid': 8, 'fixture_end': 16}, bindings
    command('optimize', ['opt-18', '-load-pass-plugin', abi,
        '-passes=default<O2>,ebpfos-abi-debug,verify', build / 'lowered.bc', '-o', build / 'final.bc'])
    command('audit-closure', [selector, '--input', build / 'final.bc', '--root',
        'linker_storage_driver', '--out', build / 'audit.bc', '--graph', out / 'closure.tsv'])
    command('emit-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        build / 'final.bc', '-o', build / 'closure.o'])
    command('bpf-disassembly', ['llvm-objdump-18', '-dr', build / 'closure.o'])
    library = canonical / 'libbpf-current-cc0b.a'
    command('loader', ['cc', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
        HERE / 'list_closure_runner.c', library, '-lelf', '-lz', '-lzstd', '-o', build / 'runner'])
    command('compiler', ['clang-18', '--version'])
    command('repository-revision', ['git', 'rev-parse', 'HEAD'])
    for name in ('oracle', 'native.map', 'region.bc', 'source.bc', 'lowered.bc', 'final.bc', 'closure.o', 'runner'):
        shutil.copy2(build / name, out / name)
    for path in (Path(__file__), HERE / 'closure_fixture_kvm.py', HERE / 'linker_storage_driver.c',
                 HERE / 'list_closure_runner.c', IDIOMS / 'linker_storage.cpp', source, script):
        shutil.copy2(path, out / path.name)
    (out / 'identities.json').write_text(json.dumps({str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (image, lower, abi, selector, library, build / 'closure.o',
                     ROOT / 'kernel/kernel/bpf/verifier.c')}, indent=2) + '\n')
    native = run_guest(ROOT, out, build, image, 'native', 'linker_storage_driver', [1024, 1024], commands)
    bpf = run_guest(ROOT, out, build, image, 'bpf', 'linker_storage_driver', [1024, 1024], commands)
    spec = importlib.util.spec_from_file_location('closure_runs', HERE / 'run-list-closures.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _, summary = module.compare_runs(native, bpf, ['region_reset', 'region_put'],
        [1024, 1024], require_state=True, case_groups=[0, 1])
    summary.update({'compiler_fixture_only': True, 'new_linux_admitted_functions': 0,
        'rcu_read_side_completed': False, 'user_transfer_completed': False})
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
