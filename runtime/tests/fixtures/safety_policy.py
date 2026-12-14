"""Compile, load and record paired policy fixtures without executing them."""
import csv
import errno
import gzip
import io
import json
from pathlib import Path

from runtime.tests.fixtures.asmjit import make_records
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


def build_driver(tmp_path, run):
    library = libbpf()
    # bpf_helpers.h includes the bpf_helper_defs.h that the libbpf build
    # generates next to the archive; a fresh kernel checkout has none.
    includes = ['-I'+str(library.parent), '-I'+str(library.parent.parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'),
                '-I'+str(ROOT/'kernel/include/uapi'),
                '-I/usr/include/x86_64-linux-gnu']
    driver = tmp_path/'driver'
    run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
         library, '-lelf', '-lz', '-lzstd', '-o', driver])
    return driver, includes


def build_fixtures(tmp_path, run, cases):
    driver, includes = build_driver(tmp_path, run)
    files = {'driver': driver}
    for name, (case, _, _) in cases.items():
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
             *includes, f'-DCASE={case}', '-c', ROOT/'runtime/tests/safety_policy_entry.c',
             '-o', obj])
        files[obj.name] = obj

        if name == 'native_record':
            # Same instructions as the admitted pair, plus an unreferenced
            # record from the existing native-sequence fixture.
            make_records(tmp_path)
            run(['llvm-objcopy-18', '--add-section', f'.bpf.native={tmp_path}/2.records', obj])
    return files, includes


def profile_inputs(request, directory):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output = output/directory
    output.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = run_logged(argv, check=False, newline='\n', commands=commands,
                            record=output/'commands.json', record_output=True, text=True)
        assert result.returncode == 0, commands[-1]

    return image, output, run


def run_profiles(tmp_path, image, output, files, cases):
    names = list(cases)
    # The lock and RCU fixtures use sleepable syscall entries.
    sleepables = [name for name, (case, _, _) in cases.items()
                  if 1 <= case <= 6 or 12 <= case <= 17]
    plains = [name for name in names if name not in sleepables]
    launch = 'set -e\n'
    for policy, flag in (('safe', '--safe'), ('livepatch', '')):
        for group, extra, group_names in (
                ('plain', '', plains), ('sleep', ' --sleepable', sleepables)):
            arguments = ' '.join('/'+name+'.o' for name in group_names)
            launch += (f'/driver {flag}{extra} {arguments} > /output/{policy}-{group}.csv'
                       f' 2> /output/{policy}-{group}.log\n'
                       f'echo $? > /output/{policy}-{group}.rc\n')
            for index, name in enumerate(group_names):
                launch += (f'mv /output/control-{index}.verifier'
                           f' /output/{policy}-{name}.verifier\n')
    if 'b2_pair' in cases:
        # The control and the trusted request differ only in tier.
        launch += ('/driver --safe --sleepable --trusted /b2_pair.o > /output/safe-trusted.csv'
                   ' 2> /output/safe-trusted.log\n'
                   'echo $? > /output/safe-trusted.rc\n')
    guest(tmp_path/'guest', output, Path(image).resolve(), files, launch, 'profiles',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'profiles'/(name+'.gz')).read_bytes()).decode()

    def rows(label, expected):
        assert read(label+'.rc').strip() == '0', read(label+'.log')
        data = list(csv.DictReader(io.StringIO(read(label+'.csv'))))
        assert [r['object'] for r in data] == [f'/{n}.o' for n in expected], data
        assert all(r['runs'] == '0' for r in data), data
        return data

    for policy in ('safe', 'livepatch'):
        results = {}
        for group, members in (('plain', plains), ('sleep', sleepables)):
            data = rows(f'{policy}-{group}', members)
            for name, row in zip(members, data, strict=True):
                _, safe, livepatch = cases[name]
                expected = safe if policy == 'safe' else livepatch
                assert row['loaded'] == expected, (policy, name, row)
                if expected == '1':
                    assert row['error'] == '0', row
                elif name == 'native_record':
                    assert int(row['error']) == -errno.EINVAL, row
                else:
                    assert int(row['error']) < 0, row
                results[name] = row['loaded']
        (output/f'{policy}-results.json').write_text(json.dumps(results, indent=2)+'\n')
    if 'b2_pair' in cases:
        trusted, = rows('safe-trusted', ['b2_pair'])
        assert trusted['loaded'] == '0' and int(trusted['error']) == -errno.EINVAL, trusted
    return {policy: {name: read(f'{policy}-{name}.verifier') for name in names}
            for policy in ('safe', 'livepatch')}
