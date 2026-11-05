"""Build a finite AOT control for the complete projected-Native-formal class.

Use the current Native cohort, prepared Kbuild work, a new owned input
directory, and raw output directory, in order. Extract the complete class
from that cohort rather than borrowing units from an earlier Native build.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
import run as runner
from tests.compiler.btf import btf_types
from tools.eval.measure import run_step
from tools import toolchain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native', 'work', 'inputs', 'raw'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    native, work, inputs, raw = (
        getattr(args, key).resolve() for key in ('native', 'work', 'inputs', 'raw'))
    inputs.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    profile = native/'compiler-current'
    profile.mkdir(exist_ok=True)
    runner.KERNEL_BUILD = work
    runner.CACHE = None
    runner.FROZEN_STAGES = None
    runner.build_all(profile, raw/'compiler', 2)
    for name in ('census-unit', 'constant-names', 'koperation-ids',
                 'native-functions', 'link-units'):
        toolchain.install(name, profile/name)
    tools = profile
    modules = json.loads((native/'source-modules.json').read_text())
    run_step(raw, 'features', list(map(str, [sys.executable, ROOT/'tools/compiler.py', 'sections',
        'capture-features', native/'native.bzImage', native/'native.vmlinux', native])))
    run_step(raw, 'native-symbols', list(map(str, [profile/'native-functions', native/'native.vmlinux'])))
    run_step(raw, 'native-entry-roles', list(map(str, [profile/'link-units', modules[0],
        native/'native.vmlinux', *[arg for module in modules[1:]
                                 for arg in ('--source-module', module)]])))
    roles = json.loads((raw/'native-entry-roles.log').read_text())['entries']
    private = {entry['symbol'] for entry in roles if entry.get('private_to_holders')}
    callable_names = set((raw/'native-symbols.log').read_text().splitlines())-private
    (native/'native-callable-symbols.txt').write_text(
        ''.join(name+'\n' for name in sorted(callable_names)))
    rows = {}
    for index, module in enumerate(modules):
        inventory = inputs/'inventory'/str(index)
        inventory.mkdir(parents=True, exist_ok=True)
        run_step(raw, 'inventory-'+str(index), list(map(str, [profile/'units', '--input', module,
            '--out', inventory, '--inventory', '--native-pointer-results'])))
        for row in csv.DictReader((inventory/'functions-0.tsv').open(), delimiter='\t'):
            rows[row['function']] = dict(row, module=index)
    types = btf_types(native/'native.vmlinux')

    def projected(identity):
        while identity and types[identity]['kind'] in (8, 9, 10, 11, 18):
            identity = types[identity]['target']
        return bool(identity and types[identity]['name'].startswith('__ebpfos_bits'))

    selected = {item['name'] for item in types.values() if item['kind'] == 12
                and any(projected(identity) for _, identity in struct.iter_unpack(
                    '<II', types[item['target']]['payload']))}
    class_names = sorted(selected)
    selected.add('hex_to_bin')  # The existing live test's continuing observer.
    pending = list(selected)
    while pending:
        name = pending.pop()
        for callee in rows[name]['callees'].split(','):
            if callee in rows and callee not in callable_names and callee not in selected:
                selected.add(callee)
                pending.append(callee)
    population = [rows[name] for name in sorted(selected)]
    (raw/'selection.json').write_text(json.dumps(dict(
        projected_formal_functions=class_names, observer='hex_to_bin',
        source_units=population), indent=2)+'\n')
    for leaf in ('native.o', 'native.vmlinux', 'native.bzImage', 'fixture.ko'):
        alias = inputs/leaf
        alias.unlink(missing_ok=True)
        alias.symlink_to(native/leaf)
    for leaf in ('kernel.config', 'native-kcflags.txt', 'link.json'):
        shutil.copyfile(native/leaf, inputs/leaf)

    def step(label, module, *arguments, heavy=False):
        run_step(raw, label, [sys.executable, '-m', module, *map(str, arguments)],
                 heavy=heavy, minimum_memory=12 if heavy else None)

    with tempfile.TemporaryDirectory(prefix='live-projected-', dir='/var/tmp') as directory:
        scratch = Path(directory)
        os.environ.update(TMPDIR=str(scratch), EBPFOS_TEST_TOOLS=str(scratch/'tools'),
                          EBPFOS_SOURCE_CACHE=str(scratch/'cache'))
        os.environ.pop('EBPFOS_LIVEAOT_CONFIG', None)
        fixture = scratch/'module'
        fixture.mkdir()
        shutil.copyfile(ROOT/'runtime/tests/entry_link_fixture.c', fixture/'entry_link_fixture.c')
        (fixture/'Makefile').write_text('obj-m := entry_link_fixture.o\n')
        make = ['make', '-s', '-C', str(ROOT/'kernel'), 'O='+str(work), 'LLVM=-18',
                'PAHOLE='+str(ROOT/'scripts/pahole-globals.sh')]
        run_step(raw, 'module-prepare', [*make, 'modules_prepare'])
        run_step(raw, 'fixture', [*make, 'M='+str(fixture),
                 'KBUILD_EXTRA_SYMBOLS='+str(work/'vmlinux.symvers'), 'modules'])
        shutil.copyfile(fixture/'entry_link_fixture.ko', native/'fixture.ko')
        runner.CACHE = None
        runner.BPF_CPU = 'v4'
        runner.FROZEN_STAGES = None
        runner.KERNEL_BUILD = scratch/'native-image'
        runner.KERNEL_BUILD.mkdir()
        (runner.KERNEL_BUILD/'vmlinux').symlink_to(native/'native.vmlinux')
        extracted = scratch/'source'
        for index, module in enumerate(modules):
            members = [row['id'] for row in population if row['module'] == index]
            if members:
                folder = extracted/str(index)
                folder.mkdir(parents=True)
                run_step(raw, 'extract-'+str(index), list(map(str, [profile/'units', '--input', module,
                    '--out', folder, '--native-pointer-results', '--select='+','.join(members)])))
        census = inputs/'census'
        census.mkdir(exist_ok=True)

        def lower(row):
            identity = str(row['module'])+'_'+row['id']
            folder = scratch/identity
            folder.mkdir()
            source = extracted/str(row['module'])/(row['id']+'.bc')
            copied = folder/'source.bc'
            shutil.copyfile(source, copied)
            logs = raw/'lower'/identity
            logs.mkdir(parents=True, exist_ok=True)
            stage, message, obj = runner.lower(profile, copied, folder, logs)
            retained = census/identity
            retained.mkdir(exist_ok=True)
            alias = retained/'logs'
            alias.unlink(missing_ok=True)
            alias.symlink_to(logs)
            shutil.copyfile(copied, retained/'source.bc')
            if stage in ('compiled', 'codegen'):
                lowered = runner.final_lowered_unit(folder, runner.stages(profile, copied, folder))
                shutil.copyfile(lowered, retained/'lowered.bc')
            if obj:
                shutil.copyfile(obj, retained/'program.o')
            result = dict(id=identity, function=row['function'], stage=stage,
                          object=str(retained/'program.o') if obj else '', error=message)
            (logs/'result.json').write_text(json.dumps(result, indent=2)+'\n')
            print(row['function'], stage, flush=True)
            return result

        with ThreadPoolExecutor(max_workers=2) as workers:
            records = list(workers.map(lower, population))
        (census/'compilation.json').write_text(json.dumps(records, indent=2)+'\n')
        prepared = inputs/'prepared'
        step('prepare', 'tools.aot.census', '--census', census, '--native', native/'native.o',
             '--output', prepared, '--compiler', tools/'census-unit',
             '--codegen', profile/'bpf-codegen', '--jobs', 2,
             '--native-symbols', native/'native-callable-symbols.txt', heavy=True)
        run_step(raw, 'bindings', [str(profile/'koperation-ids'), str(native/'native.vmlinux'),
                                  str(native/'native.vmlinux')], heavy=False)
        step('pools', 'tools.aot.prepare_image_inputs', '--inputs', prepared,
             '--names-tool', tools/'constant-names', '--bindings', raw/'bindings.log',
             '--codegen', profile/'bpf-codegen', '--jobs', 2)
        step('exporter', 'tools.aot.build_export', '--kernel-source', ROOT/'kernel',
             '--output', native/'exporter-current')
        step('export', 'tools.aot.census_export', '--files', prepared/'export/files.json',
             '--constant-pools', prepared/'pools.json', '--driver', native/'exporter-current/image_export',
             '--kernel-image', native/'native.bzImage', '--run', raw/'export-kvm',
             '--output', inputs/'export', '--native', native/'native.o',
             '--objtool', work/'tools/objtool/objtool', '--config', inputs/'kernel.config',
             '--source-config', inputs/'kernel.config', heavy=True)
        step('link', 'tools.aot.build', '--kernel-source', ROOT/'kernel', '--work', work,
             '--inputs', inputs, '--config', inputs/'kernel.config',
             '--manifest', inputs/'export/manifest.json', '--link-only',
             '--pahole', ROOT/'scripts/pahole-globals.sh', heavy=True)
        for leaf in ('entries.json', 'image.tsv'):
            alias = inputs/leaf
            alias.unlink(missing_ok=True)
            alias.symlink_to(prepared/leaf)
        loader = inputs/'image-link'
        run_step(raw, 'loader', ['clang-18', '-O2', '-static', '-std=gnu11',
            '-D__EXPORTED_HEADERS__', '-I'+str(ROOT/'kernel/include/uapi'),
            '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
            *[str(ROOT/'runtime/link'/leaf) for leaf in
              ('image_link.c', 'entry_bpf.c', 'kernel_rule.c', 'cgroup_rule.c')],
            str(native/'exporter-current/libbpf/libbpf.a'), '-lelf', '-lz', '-lzstd',
            '-lpthread', '-o', str(loader)], heavy=False)
        os.environ['EBPFOS_LIVEAOT_INPUTS'] = str(inputs)
        run_step(raw, 'kvm', [sys.executable, '-m', 'pytest', '-q', '--guest',
            '--basetemp='+str(scratch/'test'), '--guest-results='+str(raw/'kvm'),
            'runtime/tests/test_aot_live_kvm.py::test_source_live_replace[aot-entry]'],
            minimum_memory=12)


if __name__ == '__main__':
    main()
