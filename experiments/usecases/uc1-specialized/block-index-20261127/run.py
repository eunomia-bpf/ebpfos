"""UC1 fixed-key block index workload and untimed completion entry record.

Only the userspace reader is built. Reuse the retained Native image, shared
guest launcher and finite instruction/task observer. Admission and publication
remain with the existing producer and loader.
"""
import argparse
import errno
from importlib import import_module
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
TREE = Path('/workspaces/store/trees/edit-loop-native')
FUNCTIONS = ('virtblk_done', 'virtblk_request_done', 'blk_mq_end_request')


def symbols(tree):
    lines = subprocess.check_output(
        ['nm', '-S', '--defined-only', str(tree/'inputs/native.vmlinux')], text=True)
    result = {}
    for line in lines.splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[-1] in (*FUNCTIONS, '__preempt_count'):
            result[fields[-1]] = dict(address=int(fields[0], 16), size=int(fields[1], 16))
    return result


def layout(tree):
    from tools.aot.tasks import struct_members
    return struct_members(tree/'inputs/native.vmlinux',
                          dict(request=['__sector', '__data_len', 'cmd_flags']))


def workload_paths(tree):
    out = tree/'inputs/workloads/block-index'
    return out, out/'btree-kv', out/'btree.data'


def prepare(tree, out):
    from experiments.perf.attribution.applications import require_static_binary
    product, binary, data = workload_paths(tree)
    with (out/'make.log').open('w') as log:
        subprocess.run(['make', '-j'+str(os.cpu_count() or 1), '-C', str(HERE),
                        'OUT='+str(product)], stdout=log, stderr=subprocess.STDOUT, check=True)
    require_static_binary(binary)
    # Host controls establish file traversal/value checks, never guest execution.
    oracle = out/'oracle.bin'
    commands = [([str(binary), '--oracle', str(data), str(oracle)], 'host-oracle.json'),
                ([str(binary), '--run', str(data), str(oracle), 'plain', '4096',
                  'host-plain'], 'host-plain.json')]
    for command, name in commands:
        with (out/name).open('w') as stream:
            subprocess.run(command, stdout=stream, check=True)
    # The completion mode must expose an absent offload rather than silently
    # doing userspace node traversal and reporting it as changed execution.
    result = subprocess.run([str(binary), '--run', str(data), str(oracle),
                             'completion', '4', 'host-no-offload'], capture_output=True)
    (out/'host-no-offload.json').write_bytes(result.stdout)
    (out/'host-no-offload.stderr').write_bytes(result.stderr)
    observed = json.loads(result.stdout)
    if result.returncode != 1 or observed['error'] != errno.ENODATA or observed['lookups'] != 0:
        raise RuntimeError('completion-mode control did not expose absent node reissue')
    (out/'host-control.json').write_text(json.dumps(dict(
        ordinary_lookup=True, every_value_compared=True,
        absent_offload_exposed=True, guest_execution=False), indent=2)+'\n')


def launch(entries):
    script = '''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/index-kv
$bb cat /sys/class/block/vda/dev > /output/data-device
$bb cat /proc/partitions > /output/partitions
/btree-kv --oracle /dev/vda /tmp/values > /output/oracle.json
$bb stty -F /dev/ttyS0 raw -echo
'''
    for phase, (name, entry) in enumerate(entries.items()):
        script += f'''
$bb printf 'USECASE_JIT_BEGIN {phase} index 0 {entry['address']:x} {entry['size']} {name} %s\\n' "$$" > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_GO ]
$bb sh -c 'echo $$ > /sys/fs/cgroup/index-kv/cgroup.procs; /bin/busybox cat /proc/self/cgroup > /output/{name}.cgroup; exec /btree-kv --run /dev/vda /tmp/values plain 64 {name}' > /output/{name}.json
$bb printf 'USECASE_JIT_DONE\\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_RELEASE ]
'''
    return script+'''$bb printf 'USECASE_JIT_CLOSE\\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_CLOSED ]
$bb dmesg > /output/dmesg
echo complete > /output/complete
'''


def entry_record(tree, out):
    from experiments.perf.attribution.run import record_inputs
    from tools.kvm_guest import guest
    applications = import_module('experiments.usecases.uc1-specialized.application_cases')
    _, binary, data = workload_paths(tree)
    entries = symbols(tree)
    offsets = layout(tree)
    preempt = entries.pop('__preempt_count')['address']
    entries = {name: entries[name] for name in FUNCTIONS}
    record_inputs(tree, out, 4, extra=(binary, data, HERE/'format.h', HERE/'lookup.c'))
    (out/'native-entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    (out/'request-offsets.json').write_text(json.dumps(offsets, indent=2)+'\n')

    def hit(observer, row):
        row['code_kind'] = 'retained Native function, not a loaded changed version'
        if row.get('gs_base_valid'):
            base = row['gs_base_candidates'][row['gs_base_register']]['value']
            address = (base+preempt) & ((1 << 64)-1)
            raw = observer.request(f'm{address:x},4')
            row['preempt_count_reply'] = raw
            count = int.from_bytes(bytes.fromhex(raw), 'little') & 0x7fffffff
            row['preempt_count'] = count
            # Non-RT frozen x86 image; same mask as include/linux/preempt.h.
            row['in_task'] = not bool(count & (0xf00000 | 0xf0000 | 0x100))
        if row['identity'] == 'virtblk_done':
            return  # This entry's first argument is a virtqueue, not a request.
        raw = observer.request('p5')  # SysV x86-64 RDI: first request argument.
        row['request_argument_reply'] = raw
        address = int.from_bytes(bytes.fromhex(raw), 'little')
        row['request_address'] = address
        for field, size in (('__sector', 8), ('__data_len', 4), ('cmd_flags', 4)):
            raw = observer.request(f'm{address+offsets["request."+field]:x},{size:x}')
            row['request_'+field+'_reply'] = raw
            row['request_'+field] = int.from_bytes(bytes.fromhex(raw), 'little')

    with tempfile.TemporaryDirectory(prefix='uc1-block-index-', dir='/var/tmp') as staging:
        def boot(extra, callback):
            guest(tree, out, tree/'inputs/native.bzImage', {'btree-kv': binary},
                  launch(entries), 'entry', cpus=4, memory_mib=2048,
                  timeout_seconds=900, on_serial=callback,
                  extra_qemu_args=('-drive', 'if=virtio,format=raw,readonly=on,cache=none,file='+str(data), *extra),
                  staging_root=Path(staging))
        # Capture the first actual context, including IRQ/idle/worker contexts.
        # Filtering to the requester would discard the evidence this task needs.
        applications.observed_jit_boot(tree, 'native', out, boot, None, on_hit=hit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'entry'))
    parser.add_argument('--tree', type=Path, default=TREE)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        product, binary, data = workload_paths(args.tree)
        if args.action == 'prepare':
            return subprocess.run(['make', '-n', '-C', str(HERE), 'OUT='+str(product)]).returncode
        print(json.dumps(dict(action=args.action, entries=symbols(args.tree),
                              offsets=layout(args.tree), binary_exists=binary.is_file(),
                              data_exists=data.is_file(), cpus=4, memory_mib=2048,
                              debugger='untimed Native entry only', out=str(args.out))))
        return 0
    # An actual hard limit inherited by all child commands, beside queue RSS
    # observations. It covers workload compilation/diagnostics and QEMU.
    limit = (2 if args.action == 'prepare' else 8) * 1024**3
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    args.out.mkdir(parents=True, exist_ok=True)
    (prepare if args.action == 'prepare' else entry_record)(args.tree, args.out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
