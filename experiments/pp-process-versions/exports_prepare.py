#!/usr/bin/env python3
"""Package an unchanged scalar export and build a focused process-view image."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image-work', 'image-out', 'baseline-image-run', 'baseline-run',
                 'rt-run', 'machine-archive', 'source']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, data):
        (out/(name+'.gz')).write_bytes(gzip.compress(data))

    def run(label, command):
        command = list(map(str, command))
        r = subprocess.run(command, capture_output=True)
        pack(label+'.log', json.dumps(dict(argv=command, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
        print(label, r.returncode, flush=True)
        r.check_returncode()
        return r.stdout

    try:
        for name in ['exports_prepare.py', 'source_policy.cpp']:
            pack(name, (HERE/name).read_bytes())
        flags = shlex.split(run('llvm-flags', ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
                                              '--libs', 'core', 'irreader', 'bitwriter', 'transformutils', 'ipo']).decode())
        run('packager-build', ['clang++-18', '-O2', '-std=c++17', '-MMD', '-MF', work/'source-policy.d', HERE/'source_policy.cpp', *flags,
                              '-o', work/'source-policy'])
        pack('source-policy', (work/'source-policy').read_bytes())
        dependency = (work/'source-policy.d').read_text().replace('\\\n', ' ')
        with zipfile.ZipFile(out/'packager-inputs.zip', 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            seen = set()
            for name in shlex.split(dependency.split(':', 1)[1]):
                path = Path(name).resolve()
                if path.is_relative_to(ROOT) and path not in seen:
                    archive.write(path, str(path.relative_to(ROOT)))
                    seen.add(path)
        source = a.baseline_run/'artifacts/to_ratio/component-final.bc'
        run('source-extract', ['llvm-extract-18', '--func=to_ratio', source, '-o', work/'original.bc'])
        run('source-package', [work/'source-policy', work/'original.bc', 'to_ratio', work/'shared-export.bc'])
        run('source-emit', ['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj', work/'shared-export.bc', '-o', work/'shared-export.o'])
        for name in ['original.bc', 'shared-export.bc', 'shared-export.o']:
            pack(name, (work/name).read_bytes())
        run('source-bytecode', ['llvm-objdump-18', '-dr', work/'shared-export.o'])
        # Exercise the existing 32-bit source return after broadening the scalar
        # packager. No replacement source body or verifier assumption is added.
        (work/'original-split.bc').write_bytes(gzip.decompress((ROOT/'results/pp-process-versions-20261016-13/original-split.bc.gz').read_bytes()))
        run('split-package', [work/'source-policy', work/'original-split.bc', 'special_mapping_split', work/'split.bc'])
        run('split-emit', ['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj', work/'split.bc', '-o', work/'split.o'])
        for name in ['original-split.bc', 'split.bc', 'split.o']:
            pack(name, (work/name).read_bytes())
        # Preserve the compiler headers that built the retained image. Compile
        # only the small services, without concurrent RT entry-source edits.
        headers = work/'headers'
        with tarfile.open(a.baseline_image_run/'native-headers.tar.gz') as archive:
            archive.extractall(headers, filter='data')
        commands = json.loads(gzip.decompress((a.rt_run/'build-commands.json.gz').read_bytes()))
        for row in commands:
            if row['label'] != 'compile-entry':
                continue
            argv = row['argv']
            for i, arg in enumerate(argv):
                prefix = '-I' if arg.startswith('-I/') else ''
                path = arg[len(prefix):]
                if path.startswith('/') and (headers/path.lstrip('/')).exists():
                    argv[i] = prefix+str(headers/path.lstrip('/'))
        (work/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        services = work/'services'
        services.mkdir()
        for name in ['function_entries.c', 'function_contract.h', 'function_arguments.h', 'function_binding.h',
                     'syscall_kfuncs.h', 'function_views.c', 'function_views.h']:
            data = ((ROOT/'kernel/kernel/ebpfos'/name).read_bytes() if name == 'function_views.h' else
                    gzip.decompress((a.baseline_image_run/(name+'.gz')).read_bytes()))
            (services/name).write_bytes(data)
        for name in ['append_function_types.cpp', 'registration.def', 'native-extra.btf']:
            (work/name).write_bytes(gzip.decompress((a.baseline_image_run/(name+'.gz')).read_bytes()))
        (work/'native-machine.o').write_bytes(gzip.decompress(a.machine_archive.read_bytes()))
        command = [sys.executable, HERE/'integrated_image.py', '--work', a.image_work, '--out', a.image_out,
                   '--rt-image', a.rt_run/'execution-image/vmlinux', '--rt-inputs', a.rt_run/'inputs.zip',
                   '--rt-commands', work/'commands.json.gz', '--machine', work/'native-machine.o',
                   '--native-set', work/'registration.def', '--source', a.source, '--field-policy',
                   '--native-prototypes', work/'native-extra.btf', '--service-source', services,
                   '--type-appender', work/'append_function_types.cpp']
        subprocess.run(list(map(str, command)), check=True)
        pack('inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
