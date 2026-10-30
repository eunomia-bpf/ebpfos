"""Matched individual and bundled loads use the same real kernel contexts."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_program_context(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    library = libbpf()
    includes = ['-I'+str(library.parent.parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'),
                '-I'+str(ROOT/'kernel/include/uapi'),
                '-I/usr/include/x86_64-linux-gnu']
    loader = tmp_path/'check'
    subprocess.run(['cc', '-O2', '-static', '-ffunction-sections', '-fdata-sections',
                    '-Wl,--gc-sections', *includes,
                    ROOT/'runtime/tests/program_context_check.c', library,
                    '-lelf', '-lz', '-lzstd', '-o', loader], check=True)
    exporter = tmp_path/'image-export'
    subprocess.run(['cc', '-O2', '-static', '-ffunction-sections', '-fdata-sections',
                    '-Wl,--gc-sections', *includes, ROOT/'runtime/aot/image_export.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', exporter], check=True)
    files = {'check': loader, 'image-export': exporter}
    names = ('task_entry', 'raw_entry', 'typed_entry', 'native_entry')
    for variant in ('good', 'bad'):
        obj = tmp_path/(variant+'.o')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                        *includes, *(['-DBAD_CONTEXT'] if variant=='bad' else []),
                        '-c', ROOT/'runtime/tests/program_context.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
        records = json.loads(subprocess.check_output(
            ['llvm-readelf-18', '--elf-output-style=JSON', '--stack-sizes', obj], text=True))[0]['StackSizes']
        frames = tmp_path/(variant+'.frames')
        frames.write_text(''.join(f"{name}\t{record['Entry']['Size']}\n"
                                  for record in records for name in record['Entry']['Functions']))
        files[frames.name] = frames
        plan = tmp_path/(variant+'.tsv')
        plan.write_text(''.join(f'/{variant}.o\t{name}\t{"nr_running" if name=="native_entry" else name}\tauto\t/{variant}.frames\n'
                                for name in names))
        files[plan.name] = plan
    launch = 'set -e\n'
    for variant in ('good', 'bad'):
        for name in names:
            label = variant+'-'+name
            launch += (f'/check single /{variant}.o {name} > /output/{label}.csv 2> /output/{label}.stderr\n'
                       f'mv /output/{name}.verifier /output/{label}.verifier\n')
        launch += f'/check bundle /{variant}.tsv > /output/{variant}-bundle.csv 2> /output/{variant}-bundle.stderr\n'
        launch += ''.join(f'mv /output/{name}.verifier /output/{variant}-bundle-{name}.verifier\n' for name in names)
        launch += (f'/image-export /{variant}.tsv /output/{variant}-export '
                   f'> /output/{variant}-export.stdout 2> /output/{variant}-export.stderr\n')
    memory = subprocess.check_output(['free', '-g'], text=True)
    assert int(memory.splitlines()[1].split()[-1]) >= 6, memory
    guest(tmp_path/'guest', output, image.resolve(), files, launch, 'program-context',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'program-context'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0', read('kernel.log')[-6000:]
    for variant in ('good', 'bad'):
        exported = {row['function']: row for row in csv.DictReader(io.StringIO(
            read(variant+'-export/loads.csv')))}
        bundled = {fields[1]: fields for line in read(variant+'-bundle.csv').splitlines()
                   if (fields := line.split(','))[0] == 'bundle'}
        for name in names:
            single, = [line.split(',') for line in read(variant+'-'+name+'.csv').splitlines()
                       if line.startswith('single,')]
            together = bundled[name]
            # Type, attach kind, sleepability and actual native argument BTF.
            assert single[3:5] == together[3:5] and single[6] == together[6], (single, together)
            # Trusted retry adds only its tier flag, retaining the entry context.
            assert int(single[5]) == (int(together[5]) & ~(1 << 11)), (single, together)
            assert single[7] == '1', single
            invalid = variant == 'bad' and name == 'typed_entry'
            assert (int(single[2]) < 0) == invalid, single
            assert together[2] == '0', together
            assert together[7] == ('1' if invalid else '0'), together
            target = 'nr_running' if name == 'native_entry' else name
            assert exported[target]['tier'] == ('trusted' if invalid else 'verified')
            assert exported[target]['load_error'] == '0'
            assert (int(exported[target]['verified_error']) < 0) == invalid
            if invalid:
                assert 'invalid bpf_context access' in read('bad-bundle-typed_entry.verifier')
    # Syscall sleepability must come from libbpf's builtin section callback.
    assert int(bundled['task_entry'][5]) & (1 << 4)
    assert not (int(bundled['native_entry'][5]) & (1 << 4))
