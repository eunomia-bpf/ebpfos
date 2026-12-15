# SPDX-License-Identifier: GPL-2.0-only
"""Compare original and lowered objects from one prepared tree in a single safe guest."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys

from runtime.tests.fixtures.safety_policy import component_files
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'config.json').read_text())
BIN = Path('.build/toolchain/llvm-bpf/bin').resolve()


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def build(tree, out):
    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                     'core', 'irreader', 'bitwriter', '--system-libs'], text=True)
    run('clang++-18', HERE / 'lower.cpp', *flags.split(), '-std=c++17', '-O1', '-o', out / 'lower')
    names = sorted({n for group in CASES.values() for n in group['inputs']})
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, HERE / 'sites.py', native, *names, stdout=stream)
    for name in names:
        ir = prepared / providers[name][0] / 'load.bc'
        rebound = out / (name + '.rebound.bc')
        run(BIN / 'census-unit', '--type-btf', native, ir, name, rebound)
        run('opt-18', '-load-pass-plugin=' + str(BIN / 'btf-types.so'),
            '-passes=ebpfos-btf-native-object-descriptions,verify', rebound, '-o', out / (name + '.bc'),
            env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)))

    for label, case in CASES.items():
        root, *callees = case['inputs']
        work = out / label
        work.mkdir()
        unit = providers[root][0]
        ir = out / (root + '.bc')
        manifest = work / 'component.json'
        manifest.write_text(json.dumps(dict(id=label, members=case['members'], entry_points=[root])))
        run(BIN / 'census-unit', '--bindings', ir, root, work / 'bindings.tsv')
        with (work / 'bindings.tsv').open() as src, (work / 'ids.csv').open('w') as dst:
            run(tree / 'compiler/koperation-ids', native, stdin=src, stdout=dst)
        if callees:
            run('llvm-link-18', ir, *['--override=' + str(out / (n + '.bc')) for n in callees],
                '-o', work / 'join.bc')
            ir = work / 'packed.bc'
            run(BIN / 'native-component', '--ir', manifest, work / 'join.bc', ir)
        with (work / 'requests.tsv').open('w') as stream:
            run(out / 'lower', ir, out / 'sites.tsv', work / 'lowered.bc', stdout=stream)
        for variant, source in [('original', ir), ('lowered', work / 'lowered.bc')]:
            obj = work / (variant + '.o')
            run(BIN / 'bpf-codegen', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
                '-stack-size-section', '--koperation-bindings=' + str(work / 'ids.csv'),
                '--aot-pool-namespace=' + unit, '--source-invariants', source, '-o', obj)
            asm = subprocess.check_output(['llvm-objdump-18', '-drh', obj], text=True)
            (work / (variant + '.asm')).write_text(asm)
            assert (' .bpf.native ' in asm) == (variant == 'original')
            if variant == 'lowered':
                rows = (work / 'requests.tsv').read_text().splitlines()
                assert rows and asm.count('R_BPF_64_32\tbpf_ebpfos_warn_once') == len(rows)


def compare(tree, out):
    files = component_files(out)
    launch = ['set -e', 'export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1',
              '/bin/busybox mount -t bpf bpf /sys/fs/bpf',
              """ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }"""]
    labels = []
    for case in CASES:
        for variant in ['original', 'lowered']:
            label = case + '-' + variant
            labels.append(label)
            files[label + '/component.json'] = out / case / 'component.json'
            files[label + '/version.o'] = out / case / (variant + '.o')
            prefix = '/output/' + label
            launch += ['rc=0', f'ebpfos publish /{label} --policy safe --library /libcomponent.so '
                       f'--scope pid --pid $$ > {prefix}.out 2> {prefix}.err || rc=$?',
                       f'echo "$rc" > {prefix}.rc',
                       f'if [ "$rc" = 0 ]; then ebpfos rollback > {prefix}.rollback; fi',
                       f'if [ -d /{label}/verifier ]; then /bin/busybox mv /{label}/verifier {prefix}.logs; fi',
                       f'ebpfos list > {prefix}.list']
    guest(out / 'work', out, tree / 'inputs/native.bzImage', files, '\n'.join(launch), 'paired',
          memory_mib=1024, retire_staging=True)

    def read(name):
        return gzip.open(out / 'paired' / (name + '.gz'), 'rt').read().strip()

    assert read('launch.rc') == '0'
    for label in labels:
        assert json.loads(read(label + '.list')) == []
        if read(label + '.rc') == '0':
            result = json.loads(read(label + '.out'))
            assert result['policy'] == 'safe' and result['tier'] == 'verified'
            assert result['entry_tiers'] == {CASES[label.split('-')[0]]['inputs'][0]: 'verified'}
            assert json.loads(read(label + '.rollback'))['rolled_back'] == result['id']
            print(label, 'verified')
        else:
            assert read(label + '.rc') == '1'
            error = read(label + '.err')
            for log in (out / 'paired' / (label + '.logs')).glob('*/*.gz'):
                error += gzip.open(log, 'rt').read()
            expected = ('cannot find address for kernel function bpf_ebpfos_warn_once'
                        if label.endswith('-lowered') else 'load failed: -EINVAL')
            assert expected in error, (label, error)
            print(label, expected)


if __name__ == '__main__':
    tree, out = (Path(arg).resolve() for arg in sys.argv[1:])
    out.mkdir()
    build(tree, out)
    compare(tree, out)
