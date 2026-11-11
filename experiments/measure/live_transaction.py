"""The live transaction of the measurement command (docs/measurement.md, number 5).

Every prepared entry of the tree's image is loaded and published through the component entry
points while a workload runs, then restored; the loader's per-function receipt says which
definitions were published and restored. The image is cut along the export batches (one guest
each, parallel), and the per-batch receipts are joined into one transaction per arm.

  native  the Native kernel, the workload only (the oracle)
  runtime the Native kernel, every entry published through the entry link (global scope)
  aot     the compiled kernel, every entry published through the per-view rule (a cgroup)

The workload output of each arm is compared with the oracle by tools.eval.measure
(replacement_rows), which also reads the per-function receipts.

usage (run by tools.eval.measure through the config's live command):
  python3 experiments/measure/live_transaction.py --tree T --raw RAW/live
"""
import argparse
import gzip
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

WORKLOAD = '''echo EBPFOS | /bin/busybox cat
/bin/busybox printf '3\\n1\\n2\\n' | /bin/busybox sort -n
/bin/busybox dd if=/dev/zero bs=4096 count=64 2>/dev/null | /bin/busybox md5sum
/bin/busybox seq 1 200 | /bin/busybox awk '{s+=$1} END {print s}'
for i in 1 2 3; do ( : ); done; echo forked
'''
ARMS = {'native': ('native', None), 'runtime': ('native', 'entry_link'), 'aot': ('aot', 'kernel_rule')}


def launch(mode):
    link = ''
    if mode == 'entry_link':
        link = '/cand/image-link --result /output/transaction.json /cand/image.tsv -- '
    elif mode == 'kernel_rule':
        link = '/cand/image-link --result /output/transaction.json --cgroup /sys/fs/cgroup/a /cand/image.tsv -- '
    return f"""exec 2>/output/controller.stderr
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /sys/fs/cgroup
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/a
{link}/bin/sh -c '/bin/sh /workload.sh > /output/during.txt' > /output/link.out
echo $? > /output/link.rc
/bin/busybox dmesg > /output/dmesg
exit 0
"""


def batches(tree):
    """(label, image.tsv lines, files) of every export batch."""
    known = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    # A function whose export failed keeps its native body: it is not in the image to publish,
    # and one object that cannot load would abort the atomic transaction of its whole batch.
    native = set()
    for failure in json.loads((tree/'inputs/export/receipt.json').read_text()).get('failures', []):
        native.update(failure.get('functions', [failure.get('function')]))
    # Init text is freed after boot: a function that lives only there has no resident native
    # body, so the per-view rule has nothing to bind (-ENOENT, no matter which batch holds it).
    from runtime.link.image import retired_init_text
    retired = set()
    for entry in json.loads((tree/'inputs/prepared/entries.json').read_text()):
        if retired_init_text(entry.get('source_sections', [])):
            retired.add('object-'+Path(entry['object']).parent.name+'.o')
    result = []
    for label in json.loads((tree/'inputs/export/batches.json').read_text()):
        lines = [line for line in (tree/'inputs/export'/label/'image.tsv').read_text().splitlines()
                 if line.split('\t')[2] not in native and line.split('\t')[0] not in retired]
        files = {}
        for line in lines:
            fields = line.split('\t')
            for name in (fields[0], fields[4]):
                if name != '-':
                    files[name] = known[name]
        result.append((label, lines, files))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--only', action='append', default=[], help='ARM:BATCH to run alone (repeat), with kernel messages at level 7')
    parser.add_argument('--timeout', type=int, default=3600)
    parser.add_argument('--split', type=int, default=1, help='cut every batch into this many transactions')
    parser.add_argument('--from-work', action='append', default=[], help='PRIOR_RAW/ARM/work-LABEL whose image.tsv is the whole plan (repeat); replaces the export batches')
    args = parser.parse_args()
    tree, raw = args.tree.resolve(), args.raw.resolve()
    inputs = tree/'inputs'
    cut = batches(tree)
    if args.from_work:
        # Re-cut chosen transactions of an earlier run: each work folder keeps the lines it ran.
        everything = {}
        for _, lines, files in cut:
            everything.update(files)
        cut = []
        for folder in args.from_work:
            lines = (Path(folder)/'image.tsv').read_text().splitlines()
            names = {name for line in lines for name in (line.split('\t')[0], line.split('\t')[4])}
            cut.append((Path(folder).name.removeprefix('work-'), lines, {n: p for n, p in everything.items() if n in names}))
    if args.split > 1:
        # A hung or refused transaction costs its whole batch; smaller ones isolate the entry.
        pieces = []
        for label, lines, files in cut:
            size = -(-len(lines) // args.split)
            for k in range(0, len(lines), size):
                part = lines[k:k+size]
                names = {name for line in part for name in (line.split('\t')[0], line.split('\t')[4])}
                pieces.append(('%s-c%02d' % (label, k // size), part, {n: p for n, p in files.items() if n in names}))
        cut = pieces
    authority = json.loads((inputs/'prepared/export/files.json').read_text()).get('field-authority.tsv')
    (raw).mkdir(parents=True, exist_ok=True)
    (raw/'workload.sh').write_text(WORKLOAD)

    # Functions that hang the Native kernel when replaced through the global entry link
    # (found by cutting transactions down to single entries, raw/live-split5-*): reported
    # apart, left out of the runtime arm.
    hangs = set()
    if (tree/'raw/live-hangs.txt').is_file():
        hangs = set((tree/'raw/live-hangs.txt').read_text().split())

    # The per-view rule binds a function by its address in the running kernel's core text
    # (ebpfos_native_function: core_kernel_text). A function outside _stext.._etext (the
    # __exit text) has none: -ENOENT for the whole transaction of its batch.
    import subprocess
    table = subprocess.run(['llvm-nm-18', '-n', str(inputs/'aot.vmlinux')], capture_output=True, text=True,
                           check=True).stdout.splitlines()
    symbols = {}
    for row in table:
        part = row.split()
        if len(part) == 3:
            symbols.setdefault(part[2], []).append(int(part[0], 16))
    first, last = symbols['_stext'][0], symbols['_etext'][0]
    resident = lambda name: any(first <= address < last for address in symbols.get(name, []))

    def run(job):
        arm, label, lines, files = job
        if arm == 'runtime':
            lines = [line for line in lines if line.split('\t')[2] not in hangs]
        if arm == 'aot':
            lines = [line for line in lines if resident(line.split('\t')[2])]
        kernel, mode = ARMS[arm]
        work = raw/arm/('work-'+label)
        work.mkdir(parents=True, exist_ok=True)
        (work/'image.tsv').write_text('\n'.join(lines)+'\n')
        supplied = {'workload.sh': raw/'workload.sh'}
        if mode:
            supplied['cand/image-link'] = tree/'toolchain/llvm-bpf/bin/image-link'
            supplied['cand/image.tsv'] = work/'image.tsv'
            for name, path in files.items():
                supplied['cand/'+name] = path
            if authority:
                supplied['cand/field-authority.tsv'] = authority
        guest(work, raw/arm/label, inputs/(kernel+'.bzImage'), supplied, launch(mode), 'run',
              memory_mib=4096, timeout_seconds=args.timeout, retire_staging=True,
              kernel_args='loglevel=7' if args.only and args.split == 1 else '')
        print(arm, label, 'done', flush=True)

    # The oracle needs one guest; each linked arm one per batch.
    jobs = [('native', cut[0][0], cut[0][1][:1], {})]
    jobs += [(arm, label, lines, files) for arm in ('runtime', 'aot') for label, lines, files in cut]
    if args.only:
        wanted = {tuple(item.split(':')) for item in args.only}
        jobs = [job for job in jobs if any(job[0] == arm and job[1].startswith(batch) for arm, batch in wanted)]
    failed = []

    def attempt(job):
        # A guest that hangs or aborts proves nothing for its batch; the others still count.
        try:
            run(job)
        except Exception as error:
            failed.append('%s %s: %s' % (job[0], job[1], error))
            print('FAILED', job[0], job[1], error, flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in [pool.submit(attempt, job) for job in jobs]:
            future.result()
    (raw/'failed-batches.txt').write_text('\n'.join(failed)+'\n')
    if args.only:
        return
    # One arm folder as tools.eval.measure reads it: the receipt of every batch joined.
    for arm in ('native', 'runtime', 'aot'):
        folder = raw/arm
        label = next(label for label, _, _ in cut if (folder/label/'run/launch.rc.gz').is_file())
        shutil.copyfile(folder/label/'run-command.json.gz', folder/'run-command.json.gz')
        (folder/'run').mkdir(exist_ok=True)
        for name in ('launch.rc.gz', 'during.txt.gz'):
            shutil.copyfile(folder/label/'run'/name, folder/'run'/name)
        if arm == 'native':
            continue
        joined, returncode = None, 0
        for label, _, _ in cut:
            try:
                receipt = json.loads(gzip.decompress((folder/label/'run/transaction.json.gz').read_bytes()))
            except (OSError, ValueError):
                continue
            if receipt['returncode']:
                continue
            if joined is None:
                joined = receipt
            else:
                joined['functions'] += receipt['functions']
                for key in ('linked_entries', 'restored_entries'):
                    joined[key] += receipt[key]
        joined['returncode'] = returncode
        (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(joined).encode()))
    print('live transaction complete', flush=True)


if __name__ == '__main__':
    main()
