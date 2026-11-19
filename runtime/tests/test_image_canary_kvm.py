"""Cgroup selection and concurrent container versions through image links."""
import argparse
import gzip
import csv
import io
import json
from pathlib import Path
import subprocess
import struct

import pytest

from tools.kvm_guest import case_arguments, guest
from tools import toolchain
from tools.eval.function_table import observe
from runtime.link.image import prepare
from runtime.link.pipeline import emit
from tools.aot.sections import read_entry_program
from tools.aot.elf import ELF
from tests.toolchain import libbpf


def options(request):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--btf', type=Path)
    parser.add_argument('--linker', type=Path)
    parser.add_argument('--request-inputs', type=Path)
    parser.add_argument('--file-inputs', type=Path)
    parser.add_argument('--request-baseline', action='store_true')
    parser.add_argument('--global-bundle', type=Path)
    return parser.parse_args(case_arguments(request.config.getoption('--guest-config'), __file__) or [])


@pytest.mark.function_check
@pytest.mark.guest
def test_per_scope_versions_on_aot_image(request, tmp_path, *, aotdemo_iterations='128'):
    """Two live containers share lower pages through every scoped switch."""
    configured = request.config.getoption('--runtime-tree')
    tree = Path(configured).resolve() if configured else None
    args = options(request)
    supplied = args.inputs
    if not (tree or supplied):
        pytest.skip('select a persistent runtime tree or prepared AOT container image')
    inputs = tree/'inputs' if tree else Path(supplied)
    root = Path(__file__).resolve().parents[2]
    if tree:
        subprocess.run(['make','-f',root/'runtime/measure/Makefile','T='+str(tree),'scope-assets'],check=True)
        output = request.config.getoption('--guest-results')
        output.mkdir(parents=True,exist_ok=True)
        counts=json.loads((inputs/'counts.json').read_text())
        (output/'counts.json').write_text(json.dumps(counts,indent=2)+chr(10))
        (output/'export-receipt.json').write_text((inputs/'export/receipt.json').read_text())
        observe('runtime-cohort',mode='per-scope',counts=counts,
                export_receipt=str(output/'export-receipt.json'),sdk=str(tree/'build'))
    request_inputs = args.request_inputs
    if request_inputs:
        prepared = Path(request_inputs)
        _file_operations_scope(request, tmp_path, inputs, prepared, prepared/'ovl-fsync.o',
                               requests=True, baseline=args.request_baseline)
        return
    library = tree/'toolchain/llvm-bpf/libbpf/libbpf.a' if tree else libbpf()
    header = tmp_path/'btf-header'
    subprocess.run(['clang-18', '-O2', '-I'+str(root/'kernel/tools/lib'),
                    root/'tools/componentizer/btf/btf_header.c', library,
                    '-lelf', '-lz', '-lzstd', '-o', header], check=True)
    btf = args.btf or inputs/'aot.vmlinux'
    linked = ELF(btf, relocatable=False)
    symbols = {linked.symbol_name(s): (s, linked.symbol_sections[i])
               for i, s in enumerate(linked.symbols)}

    def symbol_bytes(name, size):
        symbol, section = symbols[name]
        data = linked.sections[section]
        offset = symbol[4] - data.header[3]
        return data.data[offset:offset+size]

    target = symbols['ovl_fsync'][0][4]
    if 'ebpfos_aot_entry_site_count' in symbols:
        count, = struct.unpack('<I', symbol_bytes('ebpfos_aot_entry_site_count', 4))
        sites = list(struct.iter_unpack('<QII', symbol_bytes('ebpfos_aot_entry_sites', count*16)))
        assert any(address == target and size >= offset+5 for address, offset, size in sites)
    else:
        # Current images merge native reservations and JIT entries. Require
        # actual JIT placement too, so a native control cannot satisfy this.
        # The tier is a label joined from the exporter's own manifest, not a
        # byte of the image (tools/aot/link.py).
        from tools.eval.measure import image_tiers
        verdicts = inputs/'export/manifest.json'
        rows = image_tiers(btf, verdicts if verdicts.is_file() else None)
        assert any(row['function'] == 'ovl_fsync' and row['replacement'] == 'jit'
                   and (not verdicts.is_file() or row['tier'] in ('verified', 'trusted'))
                   for row in rows)

        def address_bytes(address, size):
            for section in linked.sections:
                offset = address - section.header[3]
                if 0 <= offset and offset + size <= len(section.data):
                    return section.data[offset:offset+size]
            raise AssertionError('entry data is outside the final image')

        count, = struct.unpack('<I', symbol_bytes('ebpfos_native_entry_function_count', 4))
        table, = struct.unpack('<Q', symbol_bytes('ebpfos_native_entry_functions', 8))
        offsets, = struct.unpack('<Q', symbol_bytes('ebpfos_native_entry_offsets', 8))
        entries = struct.unpack('<'+'Q'*count, address_bytes(table, count*8))
        assert any(address == target and address_bytes(address+(offset & 0x7f), 5)
                   == bytes.fromhex('0f 1f 44 00 00')
                   for address, offset in zip(entries, address_bytes(offsets, count)))
    (tmp_path/'native_types.h').write_text(subprocess.check_output([header, btf, 'ovl_fsync'], text=True))
    source = Path(__file__).with_name('image_canary_version.c')
    ir, obj = tmp_path/'version.bc', tmp_path/'version.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-I'+str(tmp_path), '-c', source, '-o', ir], check=True)
    load = tmp_path/'load.bc'
    subprocess.run([(tree/'compiler/census-unit' if tree else inputs/'census-unit'), ir, 'ovl_fsync', load], check=True)
    emit(tmp_path, load, obj, codegen=str(tree/'compiler/bpf-codegen' if tree else inputs/'bpf-codegen'))
    file_inputs = args.file_inputs
    if file_inputs:
        _file_operations_scope(request, tmp_path, inputs, Path(file_inputs), obj)
        return
    plan = prepare([dict(object=str(obj), program=read_entry_program(obj), target='ovl_fsync',
                         tier='auto')], tmp_path/'image')
    probe = tmp_path/'probe'
    if tree:
        probe=tree/'inputs/workloads/per-scope/probe'
    else:
        subprocess.run(['clang-18', '-O2', '-static', '-Wall', '-Wextra', '-Werror',
                        str(Path(__file__).with_name('image_canary_probe.c')), '-o', probe], check=True)
    loader=tree/'toolchain/llvm-bpf/bin/image-link' if tree else (
        args.linker or toolchain.path('image-link'))
    files = {'probe': probe, 'image-link':loader,
             'lower.img':tree/'inputs/workloads/per-scope/lower.img' if tree else inputs/'lower.img'}
    files.update({'image/'+p.name: p for p in plan.parent.iterdir()})
    launch = '''exec 2>/output/demo.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /lower /upper /merged /sys/fs/cgroup
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower
/bin/busybox mkdir -p /lower/upper
/bin/busybox mount -o bind /lower/upper /upper
/bin/busybox mkdir -p /upper/a /upper/b /upper/wa /upper/wb
/bin/busybox uname -a > /output/uname.txt
/bin/busybox cat /proc/kallsyms > /output/kallsyms
if [ -r /proc/config.gz ]; then /bin/busybox cat /proc/config.gz > /output/kernel.config.gz; fi
/probe --bpf-ids > /output/bpf-before.csv
set +e
/probe --containers > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
set -e
test "$rc" = 0
# Program retirement can include task-work, workqueue and Tasks-RCU grace
# periods. Observe actual identity restoration rather than assuming one second.
wait_seconds=0
while [ "$wait_seconds" -le 30 ]; do
 /probe --bpf-ids > /output/bpf-after.csv
 echo "wait_seconds=$wait_seconds" >> /output/bpf-retirement.log
 /bin/busybox cat /output/bpf-after.csv >> /output/bpf-retirement.log
 if /bin/busybox cmp -s /output/bpf-before.csv /output/bpf-after.csv; then break; fi
 if [ "$wait_seconds" = 30 ]; then break; fi
 /bin/busybox sleep 1
 wait_seconds=$((wait_seconds + 1))
done
/bin/busybox dmesg > /output/dmesg
/bin/busybox umount /upper /lower
/bin/busybox losetup -d /dev/loop0
'''
    iterations = int(aotdemo_iterations)
    assert iterations > 0
    launch = launch.replace('/probe --containers >', f'/probe --containers {iterations} >')
    output = request.config.getoption('--guest-results')
    memory = subprocess.check_output(['free', '-g'], text=True)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    image = request.config.getoption('--kernel-image') or inputs/'aot.bzImage'
    guest(tmp_path/'guest', output, image, files, launch, 'scope-aot',
          memory_mib=2048, timeout_seconds=1200 if iterations > 128 else 180, retire_staging=True,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'), kernel_args='pti=off')

    def read(name):
        return gzip.decompress((output/'scope-aot'/(name+'.gz')).read_bytes()).decode()

    diagnostics = '\n'.join(read(name) for name in ('demo.stderr', 'controller.stderr',
                           'owner-a.stderr', 'owner-b.stderr')
                           if (output/'scope-aot'/(name+'.gz')).exists())
    assert read('launch.rc').strip() == '0', diagnostics
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    rows = list(csv.DictReader(io.StringIO(read('versions.csv'))))
    phases = [('before', [0, 0]), ('b-selected', [0, 11]),
              ('both-selected', [11, 11]), ('b-rollback', [11, 0]), ('all-restored', [0, 0])]
    assert [(r['phase'], r['container'], int(r['fsync_errno'])) for r in rows] == [
        (phase, container, values[i]) for phase, values in phases for i, container in enumerate('ab')]
    for key in ('page0_pfn', 'page1_pfn', 'lower_inode', 'lower_device'):
        assert len({row[key] for row in rows}) == 1
        assert int(rows[0][key]) != 0
    for key in ('mount_ns', 'net_ns', 'pid_ns'):
        assert len({row[key] for row in rows}) == 2
    assert all(int(row['iterations']) >= iterations and int(row['checked_iterations']) == iterations
               for row in rows)
    switches = list(csv.DictReader(io.StringIO(read('switches.csv'))))
    assert [row['operation'] for row in switches] == [phase for phase, _ in phases[1:]]
    assert all(0 < int(row['nanoseconds']) <= int(row['settled_nanoseconds']) for row in switches)
    for container in 'ab':
        receipt = json.loads(read(f'transaction-{container}.json'))
        assert receipt['returncode'] == 0
        load = receipt['functions'][0]['copies'][0]['load']
        assert load['program_id'] > 0 and load['target_btf_id'] > 0
        assert load['publication'] == dict(mechanism='kernel_rule', published=True, restored=True)
        assert load['verified_error'] == 0, load['rejection']
    assert read('bpf-before.csv') == read('bpf-after.csv')
    dmesg = read('dmesg')
    assert not any(marker in dmesg for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))


def _file_operations_scope(request, work, inputs, supplied, body, *, requests=False, baseline=False):
    output = request.config.getoption('--guest-results')
    image = request.config.getoption('--kernel-image')
    assert output and image
    files = {name: supplied/name for name in ('controller', 'fixture.ko')}
    files.update({'ovl-fsync.o': body, 'lower.img': inputs/'lower.img',
                  'identities': inputs/'canary-probe'})
    launch = """set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /lower /upper /merged
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower
/bin/busybox mkdir -p /lower/upper
/bin/busybox mount -o bind /lower/upper /upper
/bin/busybox mkdir -p /upper/a /upper/wa
/bin/busybox mount -t overlay overlay -o lowerdir=/lower/data,upperdir=/upper/a,workdir=/upper/wa,index=off /merged
/bin/busybox insmod /fixture.ko
/identities --bpf-ids > /output/bpf-before.csv
set +e
L6_PLT_FILE_POC=1 /controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
set -e
wait_seconds=0
while :; do
 /identities --bpf-ids > /output/bpf-after.csv
 echo "$wait_seconds" >> /output/bpf-retirement.log
 if /bin/busybox cmp -s /output/bpf-before.csv /output/bpf-after.csv; then break; fi
 test "$wait_seconds" -lt 30
 /bin/busybox sleep 1
 wait_seconds=$((wait_seconds+1))
done
/bin/busybox dmesg > /output/dmesg
test "$rc" = 0
/bin/busybox umount /merged /upper /lower
/bin/busybox losetup -d /dev/loop0
wait_seconds=0
while ! /bin/busybox rmmod kernel_rule_fixture; do
 test "$wait_seconds" -lt 30
 /bin/busybox sleep 1
 wait_seconds=$((wait_seconds+1))
done
/bin/busybox dmesg > /output/dmesg
"""
    if requests:
        launch = launch.replace('L6_PLT_FILE_POC=1', 'L6_PLT_REQUESTS=1'+(' L6_PLT_REQUEST_BASELINE=1' if baseline else ''))
    guest(work/'file-guest', output, image, files, launch, 'process-file',
          memory_mib=2048, timeout_seconds=1800 if requests else 600, retire_staging=True,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'), kernel_args='pti=off')

    def read(name):
        return gzip.decompress((output/'process-file'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == read('controller.rc').strip() == '0', read('controller.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    if requests:
        rows = list(csv.DictReader(io.StringIO(read('requests.csv'))))
        assert len(rows) == (1 if baseline else 12)
        assert all(row['iterations'] == '1000000' and row['wrong'] == '0' for row in rows)
        if not baseline:
            assert {row['case'] for row in rows} >= {
                'file_selected', 'file_unselected', 'forced_async',
                'other_process_inherited', 'rollback', 'reselected', 'detached'}
            threads = [row for row in rows if row['case'].startswith('thread_')]
            assert len(threads) == len({row['tid'] for row in threads}) == 4
            assert len({row['process'] for row in threads}) == 1
        assert read('bpf-before.csv') == read('bpf-after.csv')
        assert not any(marker in read('dmesg') for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
        return
    objects = list(csv.DictReader(io.StringIO(read('file-objects.csv'))))
    assert {row['selected'] for row in objects} == {'0', '1'}
    assert len({row['identity'] for row in objects}) == len(objects)
    negative = list(csv.DictReader(io.StringIO(read('file-other-process.csv'))))
    assert negative and any(row['would_select_parent'] == '1' for row in negative)
    assert all(row['pid'] != row['parent_pid'] and row['binding'] == row['task_number'] == '0'
               for row in negative)
    costs = list(csv.DictReader(io.StringIO(read('file-cost.csv'))))
    assert len(costs) == 21 and all(row['iterations'] == '1000000' and row['wrong'] == '0' for row in costs)
    assert read('bpf-before.csv') == read('bpf-after.csv')
    assert not any(marker in read('dmesg') for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))


@pytest.mark.guest
def test_image_canary(request, tmp_path):
    supplied = request.config.getoption('--image-link-inputs')
    if not supplied:
        pytest.skip('provide --image-link-inputs for prepared image-link inputs')
    inputs = Path(supplied)
    files = {'image-link': toolchain.path('image-link'), 'probe': inputs/'canary-probe'}
    for path in (inputs/'canary').iterdir():
        files['image/'+path.name] = path
    source_probe = (inputs/'source-probe').is_file()
    if source_probe:
        files['source-probe'] = inputs/'source-probe'
    source_before = '/source-probe page-fault > /output/source-before.txt' if source_probe else ''
    source_canary = '/source-probe page-fault > /output/source-canary.txt || exit 2; ' if source_probe else ''
    source_restored = "(/bin/busybox sh -c 'echo 0 > /sys/fs/cgroup/canary/cgroup.procs; exec /source-probe page-fault') > /output/source-restored.txt" if source_probe else ''
    launch = f'''set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/canary
/probe native > /output/native-before.txt
{source_before}
/image-link --cgroup /sys/fs/cgroup/canary /image/image.tsv -- /bin/busybox sh -c '/probe canary > /output/canary.txt || exit 2; {source_canary}/bin/busybox touch /output/ready; while [ ! -f /output/release ]; do /bin/busybox usleep 10000; done; exit 7' > /output/owner.stdout 2> /output/owner.stderr &
owner=$!
attempt=0
while [ ! -f /output/ready ]; do
 attempt=$((attempt+1))
 if [ "$attempt" -ge 200 ]; then exit 1; fi
 /bin/busybox usleep 50000
done
/probe native > /output/native-during.txt
/bin/busybox touch /output/release
set +e
wait "$owner"
echo $? > /output/owner.rc
set -e
/probe native > /output/native-after.txt
(/bin/busybox sh -c 'echo 0 > /sys/fs/cgroup/canary/cgroup.procs; exec /probe native') > /output/canary-restored.txt
{source_restored}
'''
    global_bundle = options(request).global_bundle
    if global_bundle:
        global_bundle = Path(global_bundle)
        for path in global_bundle.iterdir():
            if path.is_file():
                files['global-image/'+path.name] = path
        script = tmp_path/'canary-workload.sh'
        script.write_text(launch)
        files['canary-workload.sh'] = script
        after = '/source-probe page-fault > /output/source-native-after.txt || status=$?' if source_probe else ''
        launch = f'''set +e
/image-link /global-image/image.tsv -- /bin/busybox sh /canary-workload.sh > /output/global-owner.stdout 2> /output/global-owner.stderr
status=$?
echo "$status" > /output/global-owner.rc
if [ "$status" -eq 0 ]; then {after or ':'}; fi
exit "$status"
'''
    output = request.config.getoption('--guest-results')
    output.mkdir(parents=True, exist_ok=True)
    guest(tmp_path, output, request.config.getoption('--kernel-image'), files, launch,
          'canary', memory_mib=12288 if global_bundle else 2048,
          timeout_seconds=600 if global_bundle else 180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'canary'/(name+'.gz')).read_bytes()).decode()

    if global_bundle:
        assert read('global-owner.rc').strip() == '0', read('global-owner.stderr')
    assert read('launch.rc').strip() == '0', read('owner.stderr')
    assert read('owner.rc').strip() == '7'
    assert read('canary.txt') == '63001,63002\n'
    assert read('native-before.txt') == read('native-during.txt') == read('native-after.txt') == read('canary-restored.txt')
    canary_count = len((inputs/'canary/image.tsv').read_text().splitlines())
    assert f'linked\t{canary_count}\n' in read('owner.stdout')
    assert f'restored\t{canary_count}\n' in read('owner.stdout')
    if source_probe:
        names = ['source-before.txt', 'source-canary.txt', 'source-restored.txt']
        if global_bundle:
            names.append('source-native-after.txt')
        results = [read(name).strip().split(',')[:3] for name in names]
        assert all(result == results[0] for result in results)
    if global_bundle:
        count = len((global_bundle/'image.tsv').read_text().splitlines())
        assert f'linked\t{count}\n' in read('global-owner.stdout')
        assert f'restored\t{count}\n' in read('global-owner.stdout')
