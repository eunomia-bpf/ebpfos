"""Replace original Linux-source bodies through L1 and unpadded view mappings."""
from collections import defaultdict
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
from runtime.native.native_build import observer_module
import shlex
import struct
import subprocess

import pytest

from runtime.link.image import prepare, pack_object, retired_init_text, retired_image_functions
from tools.kvm_guest import case_arguments, guest
from tools import toolchain
from tools.eval.function_table import observe


def options(request):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--inputs', type=Path)
    return parser.parse_args(case_arguments(request.config.getoption('--guest-config'),
                                            request.node.nodeid) or [])


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'runtime-view', 'aot-entry', 'aot-view'])
def test_source_live_replace(request, tmp_path, mode):
    args = options(request)
    configured = args.config
    config = Path(configured) if configured else (Path(__file__).resolve().parents[2]/
                                                'experiments/aot/a3d/rung1/config.json')
    document = json.loads(config.read_text())
    tree = Path(document['tree']) if document.get('tree') else None
    if tree:
        document = {**document,
                    'boot': json.loads((tree/'inputs/measurement.json').read_text())['boot'],
                    'kernel_work': str(tree/'build'),
                    'link': {'kernel_source': str(tree/'kernel')},
                    'pahole': str(Path(__file__).resolve().parents[2]/'scripts/pahole-globals.sh')}
    supplied = args.inputs or (str(tree/'inputs/prepared') if tree else None)
    if not supplied:
        pytest.skip('add prepared inputs or a persistent tree config to --guest-config for this test')
    inputs = Path(supplied)
    rung = document.get('boot', document.get('B_workloads', document))
    if isinstance(rung, str):
        rung = json.loads(Path(rung).read_text())
    output = request.config.getoption('--guest-results')/mode
    if tree:
        output.mkdir(parents=True, exist_ok=True)
        counts = json.loads((tree/'inputs/counts.json').read_text())
        (output/'counts.json').write_text(json.dumps(counts, indent=2)+chr(10))
        (output/'export-receipt.json').write_text((tree/'inputs/export/receipt.json').read_text())
        observe('runtime-cohort', mode=mode, counts=counts,
                export_receipt=str(output/'export-receipt.json'), sdk=str(tree/'build'))
    image_name = 'aot' if mode.startswith('aot') else 'native'
    image = Path(rung[image_name+'_image']) if configured else inputs/(image_name+'.bzImage')
    files = {'fixture.ko': inputs/'fixture.ko', **rung.get('files', {})}
    link = document.get('link', {})
    kernel_build = document.get('kernel_work') or link.get('work')
    if kernel_build:
        module = tree/'runtime-observer' if tree else tmp_path/'observer'
        kernel_source = Path(link.get('kernel_source', Path(__file__).resolve().parents[2]/'kernel'))
        files['fixture.ko'] = observer_module(kernel_build, kernel_source, module,
            pahole=document.get('pahole') or link.get('pahole'))
    producer_entries = inputs/'entries.json'
    full = producer_entries.is_file()
    resources = document.get('runtime', rung) if full else rung
    placement = {}
    if mode != 'native':
        # Images and compiler products may be retained; the client under
        # test must come from this checkout, including its kernel UAPI.
        if tree:
            tools = tree/'toolchain/llvm-bpf'
            subprocess.run(['cmake', '--build', str(tools), '--target', 'image-link'], check=True)
            loader = tools/'bin/image-link'
        else:
            loader = toolchain.path('image-link')
        files['image-link'] = loader
        retired, retained_native = [], []
        if full:
            produced = json.loads(producer_entries.read_text())
            if tree:
                # A owns admission/JIT outcomes. Its joined manifest includes
                # everything exported by this run, including after failures;
                # missing bodies remain native in the running image.
                admitted = json.loads((tree/'inputs/export/manifest.json').read_text())
                exported = {row['function']: row for row in admitted}
                retained_native = [entry for entry in produced if entry['target'] not in exported]
                produced = [{**entry, 'tier': exported[entry['target']]['tier']}
                            for entry in produced if entry['target'] in exported]
                output.mkdir(parents=True, exist_ok=True)
                (output/'a-export.json').write_text(json.dumps(admitted, indent=2)+chr(10))
            # The final link owns lifetime: built-in exit text can also lie
            # in the allocation Linux frees after boot. Source section names
            # remain the fallback for historical focused producer inputs.
            retired_targets = retired_image_functions(tree/'inputs/native.vmlinux') if tree else set()
            retired = [entry for entry in produced
                       if entry['target'] in retired_targets or
                       retired_init_text(entry.get('source_sections', []))]
            entries = [entry for entry in produced
                       if entry['target'] not in retired_targets and
                       not retired_init_text(entry.get('source_sections', []))]
            output.mkdir(parents=True, exist_ok=True)
            (output/'retired-init.json').write_text(json.dumps(retired, indent=2)+chr(10))
            (output/'native-retained.json').write_text(json.dumps(retained_native, indent=2)+chr(10))
        else:
            sources = json.loads((inputs/'startup-prepared/entries.json').read_text())
            sources.append(dict(object=str(inputs/'source/hex.o'), program='__wk_load_test',
                                target='hex_to_bin', tier='auto'))
            manifest = {row['function']: row for row in json.loads((inputs/'manifest.json').read_text())}
            # Historical focused inputs carry source lifetimes in their export.
            # Current producer entries already own the complete transaction.
            entries = [{**entry, 'source_sections': [manifest[entry['target']].get('source_section', '')]}
                       if entry['target'] in manifest else entry for entry in sources]
        prepared = inputs/'image.tsv'
        supplied_plan = prepared.is_file() and not (tree or retired or retained_native)
        plan = prepared.resolve() if supplied_plan else prepare(
            entries, tmp_path/'image', pack_objects=full)
        # The actual prepared plan owns publication placement. Standalone
        # private roots and retired init loads need not bind an entry; their
        # source members only become replaceable through real holder copies.
        operations = plan.parent/'operations.tsv'
        methods = {(row[0], row[3]) for line in operations.read_text().splitlines()
                   if (row := line.split('\t')) and len(row) >= 4} if operations.is_file() else set()
        runtime_objects, runtime_inputs = set(), {'image.tsv'}
        for line in plan.read_text().splitlines():
            row = line.split('\t')
            runtime_objects.add(row[0])
            runtime_inputs.add(row[0])
            if len(row) > 4 and row[4] not in ('', '-') and (plan.parent/row[4]).is_file():
                runtime_inputs.add(row[4])
            bound = not (len(row) > 6 and row[6] == 'table') or (row[0], row[1]) in methods
            placement.setdefault((row[1], row[2]), set()).add(bound)
        # Real preparation directories also contain compiler inputs and logs.
        # Stage the loader's plan closure, preserving opaque sidecars verbatim.
        for name in ('functions.tsv', 'operations.tsv', 'field-authority.tsv'):
            if (plan.parent/name).is_file():
                runtime_inputs.add(name)
        for name in sorted(runtime_inputs):
            path = plan.parent/name
            staged = path
            if full and supplied_plan and name in runtime_objects:
                # Supplied plans keep their original names and opaque sidecars.
                # Compact their runtime bytes just as fresh preparation does.
                staged = tmp_path/'runtime-objects'/name
                pack_object(path, staged)
            files['image/'+name] = staged
    view = mode.endswith('view')

    def workloads(phase):
        return ''.join(
            shlex.join(workload['argv']) + f' > /output/{phase}-workload-{i}.out'
            f' 2> /output/{phase}-workload-{i}.err\n'
            for i, workload in enumerate(rung['workloads']))

    launch = '''exec 2>/output/launch.stderr
set -e
set -o pipefail
address=
while read candidate kind name rest; do
 if [ "$name" = hex_to_bin ]; then address=$candidate; break; fi
done < /proc/kallsyms
test -n "$address"
/bin/busybox insmod /fixture.ko source_address=0x$address
/bin/busybox cat /proc/entry_link_source > /output/before.bin
exec 3>/output/objects.file
exec 4>&3
/bin/busybox printf 'shared page cache\\n' >&3
/bin/busybox cat /proc/entry_link_objects > /output/objects-reader.tsv
echo $$ > /output/objects.pid
echo $$ > /sys/module/entry_link_fixture/parameters/objects_pid
/bin/busybox cat /proc/entry_link_objects > /output/objects-selected.tsv
echo 0 > /sys/module/entry_link_fixture/parameters/objects_pid
exec 3>&- 4>&-
'''
    launch += workloads('before')
    if view:
        launch += '''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 cgroup2 /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/canary
(
 trap 'echo "$?" > /output/peer.rc' EXIT
 while [ ! -f /output/stop ]; do
  phase=$(/bin/busybox cat /output/phase 2>/dev/null) || continue
  /bin/busybox printf '%s\\n' "$phase"
  /bin/busybox cat /proc/entry_link_source || exit 1
  /bin/busybox touch /output/peer-seen-$phase
 done
) | /bin/busybox gzip > /output/peer.bin.gz &
peer=$!
'''
    launch += '''
echo before > /output/phase
(
 trap 'echo "$?" > /output/worker.rc' EXIT
'''
    if view:
        launch += ' echo 0 > /sys/fs/cgroup/canary/cgroup.procs\n'
    launch += '''
 while [ ! -f /output/stop ]; do
  phase=$(/bin/busybox cat /output/phase)
  /bin/busybox printf '%s\\n' "$phase"
  /bin/busybox cat /proc/entry_link_source || exit 1
  /bin/busybox touch /output/seen-$phase
 done
) | /bin/busybox gzip > /output/worker.bin.gz &
worker=$!
while [ ! -f /output/seen-before ]; do /bin/busybox usleep 1000; done
'''
    if view:
        launch += 'while [ ! -f /output/peer-seen-before ]; do /bin/busybox usleep 1000; done\n'
    workload = ('echo during > /output/phase; '
                'while [ ! -f /output/seen-during ]; do /bin/busybox usleep 1000; done; '
                '/bin/busybox cat /proc/entry_link_source > /output/during.bin\n')
    if view:
        workload += 'while [ ! -f /output/peer-seen-during ]; do /bin/busybox usleep 1000; done\n'
    workload += workloads('during')
    if mode == 'native':
        launch += workload+'\n'
    else:
        selection = '--keep-native ' if full else ''
        if view:
            selection += '--cgroup /sys/fs/cgroup/canary '
        launch += (f"/image-link --result /output/transaction.json {selection}/image/image.tsv -- "
                   f"/bin/busybox sh -ec {shlex.quote(workload)} 2> /output/owner.err | /bin/busybox tee /output/owner.log\n")
    launch += '''/bin/busybox cat /proc/entry_link_source > /output/after.bin
echo after > /output/phase
while [ ! -f /output/seen-after ]; do /bin/busybox usleep 1000; done
'''
    if view:
        launch += 'while [ ! -f /output/peer-seen-after ]; do /bin/busybox usleep 1000; done\n'
    launch += '/bin/busybox touch /output/stop\nwait "$worker"\n'
    if view:
        launch += 'wait "$peer"\n'
    launch += workloads('after')
    output.mkdir(parents=True, exist_ok=True)
    (output/'launch.sh').write_text(launch)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    extra = list(rung.get('extra_qemu_args', []))
    if resources is not rung:
        extra.extend(resources.get('extra_qemu_args', []))
    guest(tmp_path/'guest', output, image, files, launch, 'run',
          memory_mib=resources.get('memory_mib', 2048),
          extra_qemu_args=extra,
          timeout_seconds=(rung if mode == 'native' else resources).get('timeout_seconds', 180),
          retire_staging=True)

    def read(name):
        return gzip.decompress((output/'run'/(name+'.gz')).read_bytes())

    diagnostics = read('launch.stderr')
    if (output/'run/owner.err.gz').is_file():
        diagnostics += read('owner.err')
    assert read('launch.rc').strip() == b'0', diagnostics
    snapshots = {}
    for role in ('reader', 'selected'):
        snapshots[role] = {int(row['fd']): row for row in csv.DictReader(
            io.StringIO(read('objects-'+role+'.tsv').decode()), delimiter='\t')}
        first, alias = snapshots[role][3], snapshots[role][4]
        for field in ('pid', 'start_ns', 'task', 'mm', 'file', 'inode', 'ino',
                      'mapping', 'ops', 'sb', 'dev'):
            assert first[field] == alias[field], (role, field, first, alias)
        assert int(first['pages']) > 0
        assert int(first['file'], 16) and int(first['mapping'], 16)
    assert snapshots['selected'][3]['pid'] == read('objects.pid').decode().strip()
    assert snapshots['reader'][3]['pid'] != snapshots['selected'][3]['pid']
    for field in ('file', 'inode', 'ino', 'mapping', 'ops', 'sb', 'dev'):
        assert snapshots['reader'][3][field] == snapshots['selected'][3][field], field
    expected = [int(chr(i), 16) if chr(i) in '0123456789abcdefABCDEF' else -1 for i in range(256)]
    size = 16 + 256 * 4
    original = read('before.bin')
    before, during = original[:16], read('during.bin')[:16]
    expected_payload = struct.pack('<256i', *expected)
    observations = {}
    for role in ('worker', 'peer') if view else ('worker',):
        assert read(role+'.rc').strip() == b'0'
        phases = {phase: set() for phase in ('before', 'during', 'after')}
        # Guest exports wrap each already-compressed file once more. Read
        # both layers incrementally; retain every observation without a
        # raw resident log or millions of unpacked Python integers.
        with gzip.open(output/'run'/(role+'.bin.gz.gz'), 'rb') as wrapped:
            with gzip.GzipFile(fileobj=wrapped, mode='rb') as stream:
                while line := stream.readline():
                    phase = line.rstrip(b'\n').decode('ascii')
                    assert phase in phases, (role, phase)
                    record = stream.read(size)
                    assert len(record) == size
                    assert record[16:] == expected_payload
                    if role == 'peer':
                        assert record == original, (
                            mode, phase, 'unselected peer observed the selected view')
                    phases[phase].add(record[:16])
        observations[role] = phases
    worker_entries = observations['worker']
    for phase in ('before', 'during', 'after'):
        assert (during if phase == 'during' else before) in worker_entries[phase], (
            mode, phase, 'continuing worker did not observe this version')
        assert list(struct.unpack('<256i', read(phase+'.bin')[16:])) == expected
    assert read('before.bin') == read('after.bin')
    for i, workload in enumerate(rung['workloads']):
        for stream in ('out', 'err'):
            name = f'-workload-{i}.{stream}'
            assert read('before'+name) == read('during'+name) == read('after'+name), (
                workload['name'], stream)
    if view:
        assert all(observations['peer'][phase] for phase in ('before', 'during', 'after'))
    if mode == 'native':
        assert before == during
    else:
        offset = 4 if before.startswith(b'\xf3\x0f\x1e\xfa') else 0
        assert during[offset] == 0xe9 and during != before
        if mode == 'runtime-view':
            assert before[offset:offset+5] != b'\x0f\x1f\x44\x00\x00'
        receipt = json.loads(read('transaction.json'))
        # Required-holder witnesses and source gaps must come from this
        # transaction's actual input, including repeated copies of a member.
        metadata = plan.parent/'functions.tsv'
        if metadata.is_file():
            actual_scopes = defaultdict(list)
            for function in receipt['functions']:
                for copy in function['copies']:
                    if 'load' in copy:
                        actual_scopes[(function['function'], copy['load']['program'],
                                       copy.get('reason', ''))].append(copy)
            # Stream large witnesses; keep references to the receipt's parsed
            # values instead of another serialized copy of every scope.
            with metadata.open() as stream:
                for line in stream:
                    row = line.rstrip('\r\n').split('\t')
                    if row[1] == '-':
                        continue
                    key = row[0], row[2], row[3]
                    scope = json.loads(row[-1])
                    copies = actual_scopes[key]
                    match = next((i for i, copy in enumerate(copies)
                                  if (len(row) == 5 or copy['load']['target'] == row[4]) and
                                  copy.get('scope_record') == scope), None)
                    assert match is not None, ('transaction source-copy metadata differs', key)
                    copies.pop(match)
            assert not any(actual_scopes.values()), 'unexpected transaction source-copy records'
        for function in receipt['functions']:
            for copy in function['copies']:
                load = copy['load']
                if full and load['tier'] == 'native':
                    assert load['native_error'] < 0 and load['native_rejection']
                    assert load['publication'] is None
                    continue
                assert load['program_id'] > 0
                expected = placement[(load['program'], load['target'])]
                if load['publication'] is None:
                    assert False in expected, (function['function'], load)
                    continue
                assert True in expected, (function['function'], load)
                assert load['publication'] == dict(
                    mechanism='kernel_rule' if view else 'entry_link', published=True, restored=True)
