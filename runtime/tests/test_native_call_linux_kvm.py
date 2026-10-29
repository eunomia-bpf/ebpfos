"""Run an unchanged Linux RCU wrapper through its verified source entry."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from runtime.link.image import prepare
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_linux_rcu_native_call(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_NATIVE_CALL_INPUTS')
    native = os.environ.get('EBPFOS_NATIVE_CALL_NATIVE_IMAGE')
    entries = os.environ.get('EBPFOS_NATIVE_CALL_ENTRIES')
    if not all((supplied, native, entries)):
        pytest.skip('provide the matched native image and fresh source entries')
    inputs = Path(supplied)
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=list(map(str, argv)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == 0, commands[-1]

    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'),
                '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                '-I' + str(ROOT / 'kernel/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    driver = tmp_path / 'driver'
    linker = tmp_path / 'image-link'
    for source, target in [('runtime/tests/native_call_check.c', driver),
                           ('runtime/link/image_link.c', linker)]:
        companions = [ROOT / ('runtime/link/' + name + '.c')
                      for name in ('entry_bpf', 'cgroup_rule', 'kernel_rule')] if target == linker else []
        run(['cc', '-O2', '-static', *includes, ROOT / source, *companions, library,
             '-lelf', '-lz', '-lzstd', '-o', target])
    files = {'driver': driver, 'image-link': linker,
             'fixture.ko': inputs / 'module/native_call_fixture.ko'}
    for case in (20, 21):
        obj = tmp_path / f'case-{case}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, f'-DCASE={case}',
             '-c', ROOT / 'runtime/tests/native_call_entry.c', '-o', obj])
        files[obj.name] = obj
    entry = next(e for e in json.loads(Path(entries).read_text())
                 if e['target'] == 'tlb_remove_table_sync_rcu')
    plan = tmp_path / 'plan'
    prepare([dict(entry, tier='verified')], plan)
    for path in plan.iterdir():
        if path.is_file():
            files['plan/' + path.name] = path.resolve()
    setup = '''set -e
address=
while read candidate kind name rest; do
 if [ "$name" = tlb_remove_table_sync_rcu ]; then address=$candidate; break; fi
done < /proc/kallsyms
test -n "$address"
echo "$address" > /output/source-address
/bin/busybox insmod /fixture.ko linux_sync_addr=0x$address > /output/module.log 2>&1
'''
    def invoke(label, case):
        return (f'/driver --cpu 0 --plain --execute --iterations 8 /case-{case}.o '
                f'> /output/{label}.csv 2> /output/{label}.log\n'
                f'mv /output/run-0.csv /output/{label}-values.csv\n'
                f'mv /output/control-0.verifier /output/{label}.verifier\n')

    for variant, kernel in [('native', Path(native)), ('verified', image)]:
        memory = subprocess.check_output(['free', '-g'], text=True)
        (output / f'memory-{variant}.txt').write_text(memory)
        assert int(memory.splitlines()[1].split()[-1]) >= 6
        launch = setup + invoke('skip', 21) + invoke('original', 20)
        if variant == 'verified':
            launch += ('/image-link --result /output/link.json /plan/image.tsv -- '
                       '/driver --cpu 0 --plain --execute --iterations 8 /case-20.o '
                       '> /output/linked.csv 2> /output/linked.log\n'
                       'mv /output/run-0.csv /output/linked-values.csv\n'
                       'mv /output/control-0.verifier /output/linked.verifier\n')
            launch += invoke('restored', 20)
        guest(tmp_path / ('guest-' + variant), output, kernel.resolve(), files, launch,
              variant, memory_mib=2048, timeout_seconds=240, retire_staging=True)

        def read(name):
            return gzip.decompress((output / variant / (name + '.gz')).read_bytes()).decode()

        def rows(name):
            return list(csv.DictReader(io.StringIO(read(name))))

        assert read('launch.rc').strip() == '0', read('kernel.log')[-4000:]
        phases = ('skip', 'original') if variant == 'native' else ('skip', 'original', 'linked', 'restored')
        for phase in phases:
            if phase != 'linked':
                result, = rows(phase + '.csv')
                assert result['loaded'] == '1' and result['runs'] == '8', result
            values = rows(phase + '-values.csv')
            assert len(values) == 8
            assert all(r['result'] == ('1' if phase == 'skip' else '0') for r in values), (phase, values)
        if variant == 'verified':
            result = json.loads(read('link.json'))
            assert result['returncode'] == 0, result
            assert result['linked_entries'] == result['restored_entries'] == 1, result
            assert result['loaded_programs'] == dict(verified=1, trusted=0), result
            assert result['function_counts'] == dict(verified=1, trusted=0, native=0), result
