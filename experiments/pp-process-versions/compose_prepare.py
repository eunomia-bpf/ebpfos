#!/usr/bin/env python3
"""Rebuild only cold function-view support against the retained native aggregate."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'baseline-image-run', 'rt-run', 'machine-archive', 'source']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--operations-bindings', action='store_true')
    p.add_argument('--constructor-bitcode', type=Path)
    p.add_argument('--btf-projection', action='store_true')
    p.add_argument('--discover-owner', action='store_true')
    p.add_argument('--memory-component', action='store_true')
    a = p.parse_args()
    if a.discover_owner and not (a.btf_projection and a.constructor_bitcode):
        p.error('--discover-owner requires --btf-projection and --constructor-bitcode')
    if a.btf_projection and not a.constructor_bitcode:
        p.error('--btf-projection requires --constructor-bitcode')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    try:
        (out/'compose_prepare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
        headers = work/'headers'
        with tarfile.open(a.baseline_image_run/'native-headers.tar.gz') as archive:
            archive.extractall(headers, filter='data')
        commands = json.loads(gzip.decompress((a.rt_run/'build-commands.json.gz').read_bytes()))
        for row in commands:
            if row['label'] != 'compile-entry':
                continue
            for i, arg in enumerate(row['argv']):
                prefix = '-I' if arg.startswith('-I/') else ''
                path = arg[len(prefix):]
                if path.startswith('/') and (headers/path.lstrip('/')).exists():
                    row['argv'][i] = prefix+str(headers/path.lstrip('/'))
        (work/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        services = work/'services'
        services.mkdir()
        for name in ['function_entries.c', 'function_contract.h', 'function_arguments.h', 'function_binding.h',
                     'syscall_kfuncs.h', 'function_views.c', 'function_views.h']:
            data = ((ROOT/'kernel/kernel/ebpfos'/name).read_bytes() if name.startswith('function_views.') else
                    gzip.decompress((a.baseline_image_run/(name+'.gz')).read_bytes()))
            (services/name).write_bytes(data)
        for name in ['append_function_types.cpp', 'registration.def', 'native-extra.btf']:
            (work/name).write_bytes(gzip.decompress((a.baseline_image_run/(name+'.gz')).read_bytes()))
        (work/'native-machine.o').write_bytes(gzip.decompress(a.machine_archive.read_bytes()))
        command = [sys.executable, HERE/'integrated_image.py', '--work', work/'image-build', '--out', out,
                   '--rt-image', a.rt_run/'execution-image/vmlinux', '--rt-inputs', a.rt_run/'inputs.zip',
                   '--rt-commands', work/'commands.json.gz', '--machine', work/'native-machine.o',
                   '--native-set', work/'registration.def', '--source', a.source, '--field-policy', '--compose-views',
                   '--native-prototypes', work/'native-extra.btf', '--service-source', services,
                   '--type-appender', work/'append_function_types.cpp']
        if a.operations_bindings:
            command.append('--operations-bindings')
        if a.constructor_bitcode:
            command += ['--constructor-bitcode', a.constructor_bitcode.resolve()]
        if a.btf_projection:
            command.append('--btf-projection')
        if a.discover_owner:
            command.append('--discover-owner')
        if a.memory_component:
            command.append('--memory-component')
        subprocess.run(list(map(str, command)), check=True)
        (out/'prepare-inputs.json.gz').write_bytes(gzip.compress(json.dumps(vars(a), default=str, indent=2).encode()))
    except BaseException:
        (out/'prepare-failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
        raise


if __name__ == '__main__':
    main()
