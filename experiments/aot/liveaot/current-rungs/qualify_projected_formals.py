"""Build a finite AOT control for the complete projected-Native-formal class.

Use the current Native cohort, its complete extraction manifest, prepared
Kbuild work, a new owned input directory, and raw output directory, in order.
The complete Source compilation can continue independently on its own outputs.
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native', 'manifest', 'work', 'inputs', 'raw'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    native, manifest, work, inputs, raw = (
        getattr(args, key).resolve() for key in ('native', 'manifest', 'work', 'inputs', 'raw'))
    inputs.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    profile, tools = native/'compiler-current', native/'aot-tools-current'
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
    rows = {row['function']: row for row in csv.DictReader(manifest.open(), delimiter='\t')}
    callable_names = set((native/'native-callable-symbols.txt').read_text().splitlines())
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
        runner.CACHE = None
        runner.BPF_CPU = 'v4'
        runner.FROZEN_STAGES = None
        runner.KERNEL_BUILD = scratch/'native-image'
        runner.KERNEL_BUILD.mkdir()
        (runner.KERNEL_BUILD/'vmlinux').symlink_to(native/'native.vmlinux')
        census = inputs/'census'
        census.mkdir(exist_ok=True)

        def lower(row):
            identity = '0_'+row['id']
            folder = scratch/identity
            folder.mkdir()
            source = native/'compiled-current'/identity/'source.bc'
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
