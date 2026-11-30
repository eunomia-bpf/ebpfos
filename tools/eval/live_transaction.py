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

usage (a step of the measurement command; tools.eval.measure reaches it through
the recipe's live command, and a caller may run it directly):
  python3 -m tools.eval live --tree T --raw RAW/live
"""
import argparse
import gzip
import json
import re
import shutil
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.eval.measure import image_inputs, retain_image_inputs, table  # noqa: E402
from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.rip_sampler import sample_rips  # noqa: E402
from tools.common import read_packed_json, write_csv_stream
from tools.aot.prepare import plan_inputs
from tools import toolchain

WORKLOAD = '''echo EBPFOS | /bin/busybox cat
/bin/busybox printf '3\\n1\\n2\\n' | /bin/busybox sort -n
/bin/busybox dd if=/dev/zero bs=4096 count=64 2>/dev/null | /bin/busybox md5sum
/bin/busybox seq 1 200 | /bin/busybox awk '{s+=$1} END {print s}'
for i in 1 2 3; do ( : ); done; echo forked
'''
EXCLUDED = {'planned': set(), 'export_failed': set(), 'retired_init_text': set()}
ARMS = {'native': ('native', None), 'runtime': ('native', 'entry_link'), 'aot': ('aot', 'kernel_rule')}

# A live guest is 8,192 MiB. The size is the one at which the guest's own OOM
# killer stopped taking image-link: measured on the retained 02-network live raw
# (raw/measure-20261119T201928Z, 6,212 pieces), slab_unreclaimable sat at
# 5,831-5,914 MiB of a 6,144 MiB guest in 1,184 pieces, and 307 of those had a
# plan of exactly ONE object, one of them having loaded nothing at all -- so the
# slab is high from the first load and does not grow piece by piece. Frequent
# restarts therefore cannot help, and only more memory can. A 125-load piece
# succeeds in the same run, so a completed load does release its slab; what
# fills the guest is the load in flight, not the ones before it. At 8,192 MiB
# the census's own failed-load guests show no OOM at all
# (raw/verified-census-20261116T043837Z, 5 failures, all timeouts where a load
# took 200-3,040 s), against 36 of 36 OOM-killed at 6,144
# (raw/verified-census-20261118T211847Z). A guest's measured peak RSS is its
# configured RAM plus ~1 GiB (8,471,096 KiB for an 8,192 guest), and the
# worker count divides the host's free memory by that, so this size buys the
# OOM margin at half the former width: on a quiet 61 GiB host with the 12 GiB
# reserve, 4 guests at 8 GiB against 7 at 6 GiB. That is the trade the
# measurement pays for; it is a width change, not a wall-time one per guest.
GUEST_MIB = 8192


# Loads one guest of GUEST_MIB can carry before its own OOM killer takes
# image-link: 11-15's 2,404 OOM-killed guests held a median of 8 loads, 41 at
# the 90th percentile, and 215 at most. A piece sized above the ceiling loses
# the loads it never reached; the per-object receipt keeps the answers of the
# ones it did (d356a62677), but only a piece under the ceiling publishes.
GUEST_LOAD_CEILING = 150


def launch(mode, progress=False):
    link = ''
    if mode == 'entry_link':
        link = '/cand/image-link --result /output/transaction.json /cand/image.tsv -- '
    elif mode == 'kernel_rule':
        link = '/cand/image-link --result /output/transaction.json --cgroup /sys/fs/cgroup/a /cand/image.tsv -- '
    # Focused diagnostics retain the loader's per-object progress even when
    # a guest cannot export its filesystem. Keep the controller's exit code.
    progress = progress and bool(mode)
    pipefail = 'set -o pipefail\n' if progress else ''
    output = '| /bin/busybox tee /output/link.out' if progress else '> /output/link.out'
    return f"""exec 2>/output/controller.stderr
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /sys/fs/cgroup
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/a
/bin/busybox mkdir -p /dev/shm
/bin/busybox mount -t tmpfs none /dev/shm
{pipefail}{link}/bin/sh -c '/bin/sh /workload.sh > /output/during.txt' {output}
echo $? > /output/link.rc
/bin/busybox dmesg > /output/dmesg
exit 0
"""


def census_tiers(census):
    """(object, program) -> the tier a live plan must name for it.

    A plan whose tier column says `auto` makes the loader try the verifier
    first, and a refused body's verifier state is what fills a live guest: on
    2026-11-19 a six-object piece died on its first object with
    slab_unreclaimable 5.68 GiB of a 6,144 MiB guest, and only the automatic
    tier pays that bill (2026-11-17, cont.md 991-999: a loader went from
    5.5 MB to 5.3 GB under the verifier, while the trusted tier stayed at
    5.5 MB). The census already answered every definition in this image
    (22,061 verified of 31,750), so the plan takes its answer: verified stays
    verified and everything else -- refused, over budget, or never reached --
    loads trusted, which needs no verdict of its own.
    """
    if not census:
        return {}
    sources = [Path(path) for path in census] if isinstance(census, (list, tuple)) else [Path(census)]
    expanded = []
    for source in sources:
        # An export directory holds each batch's own record of the tier it
        # admitted a body at. Its manifest.json does not: the image-link path
        # writes it, and it labels every admitted body `trusted`, so using it
        # would send verified bodies down the trusted path.
        if (source/'batches.json').is_file():
            expanded += [source/label/'objects/functions.csv'
                         for label in json.loads((source/'batches.json').read_text())]
        else:
            expanded.append(source)
    sources = [source for source in expanded if source.exists()]
    tiers = {}
    for source in sources:
        if (source/'entries.csv').is_file():
            # A verification census: it answered every definition in the image,
            # so the plan takes its answer -- verified stays verified and
            # everything else (refused, over budget, never reached) loads
            # trusted, which needs no verdict of its own.
            tiers.update({(row['object'], row['program']):
                          'verified' if row['status'] == 'verified' else 'trusted'
                          for row in table(source/'entries.csv')})
        elif source.suffix == '.csv':
            # A batch export's own record of what it admitted at which tier.
            tiers.update({(None, row['function']): row['load_tier']
                          for row in table(source) if row.get('load_tier')})
        elif source.is_file():
            # The image-link manifest: one entry per admitted body with the
            # tier it was linked at. Keyed by program name, since its `object`
            # is a path in the export rather than the plan's object name.
            tiers.update({(None, row['function']): row['tier']
                          for row in json.loads(source.read_text()) if row.get('tier')})
    return tiers


def arms_for(tree, wanted=('runtime', 'aot')):
    """The arms this image can carry, and why one cannot.

    The aot arm publishes through the per-view kernel rule, whose link names a
    cgroup (`image-link --cgroup`, `rt_cgroup_rule_create`). A configuration
    without CONFIG_CGROUPS has no cgroup2 mount, so every aot guest dies at
    `realpath("cgroup")` before its loader reads the plan: on 2026-11-19 that
    was 5,138 guests of 01-minimal, every one of them at zero loads and every
    one naming the same cause. The arm is left out instead, and the reason is
    kept so the report says number 5 is unknown for that arm, not zero.
    """
    config = Path(tree)/'inputs/kernel.config'
    if 'aot' not in wanted or not config.is_file():
        return list(wanted), ''
    if re.search(r'^CONFIG_CGROUPS=y$', config.read_text(), re.M):
        return list(wanted), ''
    return [arm for arm in wanted if arm != 'aot'], (
        'aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the '
        'per-view kernel rule publishes through a cgroup (image-link --cgroup), so this '
        'image carries no aot live arm; number 5 keeps the runtime path\'s answer and '
        'the aot path\'s number stays unknown for this configuration, not zero')


def batches(tree, census=None):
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
    # A plan line's tier column is what the loader tries first. `auto` asks for
    # the verifier, and a refused body's verifier state is what fills a live
    # guest (census_tiers). Every definition this image holds already has the
    # census's answer, so the plan names it and no live guest repeats the
    # verification the census did.
    tiers = census_tiers(census)
    for label in json.loads((tree/'inputs/export/batches.json').read_text()):
        whole = (tree/'inputs/export'/label/'image.tsv').read_text().splitlines()
        EXCLUDED['planned'] |= {line.split('\t')[2] for line in whole}
        EXCLUDED['export_failed'] |= {line.split('\t')[2] for line in whole if line.split('\t')[2] in native}
        EXCLUDED['retired_init_text'] |= {line.split('\t')[2] for line in whole
                                          if line.split('\t')[0] in retired and line.split('\t')[2] not in native}
        lines = []
        for line in whole:
            fields = line.split('\t')
            if fields[2] in native or fields[0] in retired:
                continue
            if tiers:
                fields[3] = (tiers.get((fields[0], fields[1]))
                             or tiers.get((None, fields[1])) or 'trusted')
                line = '\t'.join(fields)
            lines.append(line)
        files = {}
        for name in plan_inputs(lines):
            files[name] = known[name]
        result.append((label, lines, files))
    return result


def healthy(folder, lines, require_publication=False):
    # A transaction answers for each target in its plan when its receipt names
    # every one of them once (the serial console can drop or repeat text) and
    # reports no publication or restoration error. The loader carries on past an
    # object that fails to load and records that object's own error, so a
    # nonzero returncode with complete per-target answers is a finished batch,
    # not one whose evidence is lost (USECASE 33111e3a39); the definitions it
    # names keep their own verdicts. A caller that needs the targets actually
    # replaced passes require_publication: then each planned target must have
    # published and restored, not merely been answered.
    try:
        receipt = read_packed_json(folder/'run/transaction.json.gz', binary=True)
        names = [function['function'] for function in receipt['functions']]
        if (receipt['publication_error'] or receipt.get('restoration_error')
                or len(names) != len(set(names))
                or not {line.split('\t')[2] for line in lines} <= set(names)):
            return False
        if not require_publication:
            return True
        from tools.eval.measure import publication_outcome
        published = {row['function']: publication_outcome(row)[1] for row in receipt['functions']}
        return all(published[line.split('\t')[2]]['value'] == 1 for line in lines)
    except (OSError, ValueError, KeyError):
        return False


def replay_batches(current, folders):
    """Replay target functions using this image's objects and frame metadata.

    Object ordinals are local to an export. A configuration or source change
    can reuse an old ordinal for a different function, so retained plans supply
    target names only; every actual loader row comes from the current export.
    """
    targets, available = {}, {}
    for _, lines, files in current:
        available.update(files)
        for line in lines:
            targets.setdefault(line.split('\t')[2], line)
    result = []
    for folder in map(Path, folders):
        lines = [targets[line.split('\t')[2]]
                 for line in (folder/'image.tsv').read_text().splitlines()]
        names = set(plan_inputs(lines))
        result.append((folder.name.removeprefix('work-'), lines,
                       {name: available[name] for name in names}))
    return result


def loading_object(folder):
    """The object the loader named as loading when its receipt was lost.

    `image-link` prints `loading <object>` before each object and writes its
    receipt once, at the end, so a guest killed mid-load leaves the last such
    line as the only record of where it died. That object holds the definition
    that consumed the guest.
    """
    try:
        out = gzip.decompress((folder/'run/link.out.gz').read_bytes()).decode('utf-8', 'replace')
    except OSError:
        return None
    names = [line.split('\t', 1)[1] for line in out.splitlines() if line.startswith('loading\t')]
    return names[-1] if names else None


def answered(folder, lines):
    """Did this piece's loader finish the transaction for every target?

    A receipt names every planned target, and the loader now also writes one
    after each object, so a receipt alone does not say the piece finished: only
    one that attempted publication covers the whole piece. A killed loader's
    receipt leaves the targets it never reached unanswered.
    """
    try:
        receipt = read_packed_json(folder/'run/transaction.json.gz', binary=True)
        names = {row['function'] for row in receipt['functions']}
    except (OSError, ValueError, KeyError):
        return False
    if not receipt.get('publication_attempted'):
        return False
    return {line.split('\t')[2] for line in lines} <= names


def carried(folder):
    """How many objects this guest loaded before it stopped.

    `image-link` prints `loaded <name>` after each object it finishes, so a
    guest the kernel killed carried exactly the objects it printed. That count
    is the one measurement of what this image costs in this guest, and it is
    what `isolate_parts` cuts the next piece to.
    """
    try:
        out = gzip.decompress((folder/'run/link.out.gz').read_bytes()).decode('utf-8', 'replace')
    except OSError:
        return 0
    return sum(1 for line in out.splitlines() if line.startswith('loaded\t'))


def resumable_pieces(raw):
    """Completed exports and failed parents already split on this image.

    The caller explicitly continues the same installed-image run. Reuse a
    completed failure too: its retained output determines the same children,
    whose individual receipts remain the publication evidence.
    """
    def arm_pieces(arm):
        folders = {p.name: p for p in (raw/arm).glob('batch-*') if p.is_dir()}
        parents = set()
        for label in folders:
            parent = label
            while '-' in parent:
                parent = parent.rsplit('-', 1)[0]
                parents.add(parent)
        return {(arm, label) for label, folder in folders.items()
                if label in parents or (folder/'run/launch.rc.gz').is_file()}
    with ThreadPoolExecutor(max_workers=len(ARMS)) as pool:
        return set().union(*pool.map(arm_pieces, ARMS))


def archive_interrupted(raw, arm, label):
    """Retain a stopped leaf's raw and work plan before a new attempt."""
    folder = raw/arm/label
    if not folder.exists():
        return None
    parent = raw/'interrupted'/arm/label
    parent.mkdir(parents=True, exist_ok=True)
    index = 0
    while (parent/str(index)).exists():
        index += 1
    saved = parent/str(index)
    saved.mkdir()
    folder.rename(saved/'guest')
    work = raw/arm/('work-'+label)
    if work.exists():
        work.rename(saved/'work')
    return saved


def isolate_parts(lines, capacity):
    """Cut a piece the guest could not carry into parts it can.

    A killed guest carried `capacity` objects and died on the next one, so a
    piece of at most that many objects fits. `ceil(n/capacity)` consecutive
    parts is the widest cut the evidence supports.

    The earlier splitter removed one object per level: a piece of 133 became
    132 whole plus the killer alone, so the level count grew with the piece
    and the aot arm published 25 of 322 pieces in five hours (2026-11-18).
    """
    capacity = max(1, int(capacity))
    count = -(-len(lines) // capacity)
    if count <= 1:
        return [lines]
    size = -(-len(lines) // count)
    return [lines[start:start+size] for start in range(0, len(lines), size)]


def isolate_levels(pool, attempt, pending):
    """Hand each level of isolation pieces to the pool at once.

    `pending` holds the pieces a failed batch produced. Every piece in it is
    submitted together, so a level's halves run concurrently instead of one
    guest at a time, and pieces the level produces are drained next round.
    Serial recursion made the minimal configuration take seven hours (operator,
    2026-11-13: isolate failures in parallel, as many guests as memory allows).
    Returns the number of guests run.
    """
    total = 0
    while pending:
        level = list(pending)
        pending.clear()
        for future in [pool.submit(attempt, job) for job in level]:
            future.result()
        total += len(level)
    return total


def tier_check(raw):
    """Write each piece's definitions with the tier the loader landed on.

    A body the image labels `trusted` is loaded with BPF_F_TRUSTED_KERNEL and
    meets no verifier; a `verified` body is loaded without that flag, so it
    passed the upstream verifier on this load. The receipt carries both the
    label and the load's own flags, and publication is what a batch's link
    reached, so this table answers per definition, per arm, whether the
    publishing path loads verified definitions through the verifier.
    """
    rows = []
    for path in sorted(raw.glob('*/batch-*/run/transaction.json.gz')):
        receipt = read_packed_json(path, binary=True)
        arm = path.relative_to(raw).parts[0]
        for function in receipt['functions']:
            loads = [copy['load'] for copy in function.get('copies') or []
                     if isinstance(copy, dict) and isinstance(copy.get('load'), dict)]
            published = bool(loads) and all(
                (load.get('publication') or {}).get('published') and
                (load.get('publication') or {}).get('restored') for load in loads)
            rows.append(dict(arm=arm, function=function['function'], tier=function['tier'],
                             flags=loads[0].get('context', {}).get('flags', '') if loads else '',
                             load_error=loads[0].get('load_error', '') if loads else '',
                             verified_error=loads[0].get('verified_error', '') if loads else '',
                             published=int(published)))
    if rows:
        with (raw/'tier-check.csv').open('w', newline='') as file:
            write_csv_stream(file, rows, list(rows[0]), lineterminator='\r\n')


def main(argv=None):
    from tools.eval.function_table import event_journal
    journal = event_journal()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--census', type=Path,
                        help='census whose verdicts the plan names; verified stays verified and '
                             'every other status loads trusted, so no live guest repeats a '
                             'verification the census already answered')
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=0,
                        help='concurrent guests; 0 takes the memory bound (4 GiB guest + 1 GiB overhead, '
                             '12 GiB reserved). The isolation hands a failing batch\'s halves to this '
                             'many guests at once (operator, 2026-11-13).')
    parser.add_argument('--only', action='append', default=[], help='ARM:BATCH to run alone (repeat), with kernel messages at level 7')
    parser.add_argument('--timeout', type=int, default=900,
                        help='per-guest wall bound. A healthy piece publishes in a few minutes; a hung '
                             'one used to hold its pool slot for an hour (3600), which is what made the '
                             'transaction slow even with parallel isolation (2026-11-13).')
    parser.add_argument('--split', type=int, default=1, help='cut every batch into this many transactions')
    parser.add_argument('--no-isolate', action='store_true', help='retain a failed focused transaction without recursively halving it')
    parser.add_argument('--progress', action='store_true', help='mirror loader progress to the serial log, preserving its exit status')
    parser.add_argument('--resume', action='store_true',
                        help='continue this raw on the same installed image; reuse completed '
                             'exports and preserve stopped leaves before retrying')
    parser.add_argument('--from-work', action='append', default=[], help='PRIOR_RAW/ARM/work-LABEL whose image.tsv is the whole plan (repeat); replaces the export batches')
    parser.add_argument('--exclusions-only', action='store_true', help='write exclusions.json and stop')
    parser.add_argument('--samples', type=int, default=100000, help='most instruction-pointer samples per guest')
    parser.add_argument('--sample-delay', type=float, default=30)
    parser.add_argument('--sample-interval', type=float, default=0.05)
    parser.add_argument('--kselftest', action='store_true', help='run the system-call selftests too during the publish window')
    parser.add_argument('--kselftest-timeout', type=int, default=10)
    parser.add_argument('--image-link', type=Path, default=toolchain.HOME/'llvm-bpf/bin/image-link')
    args = parser.parse_args(argv)
    tree, raw = args.tree.resolve(), args.raw.resolve()
    inputs = tree/'inputs'
    images = dict(native_vmlinux=inputs/'native.vmlinux', boot=dict(
        native_image=inputs/'native.bzImage', aot_image=inputs/'aot.bzImage',
        aot_vmlinux=inputs/'aot.vmlinux'))
    retain_image_inputs(raw, image_inputs(images), resume=args.resume)
    cut = batches(tree, args.census)
    if args.from_work:
        cut = replay_batches(cut, args.from_work)
    if args.split > 1:
        # A hung or refused transaction costs its whole batch; smaller ones isolate the entry.
        pieces = []
        for label, lines, files in cut:
            if not lines:
                continue  # an arm with no reachable batch has nothing to cut
            size = -(-len(lines) // args.split)
            for k in range(0, len(lines), size):
                part = lines[k:k+size]
                names = set(plan_inputs(part))
                pieces.append(('%s-c%02d' % (label, k // size), part, {n: p for n, p in files.items() if n in names}))
        cut = pieces
    authority = json.loads((inputs/'prepared/export/files.json').read_text()).get('field-authority.tsv')
    (raw).mkdir(parents=True, exist_ok=True)
    workload, selftests = WORKLOAD, {}
    if args.kselftest:
        # The system-call selftests of experiments/correctness/kselftest run in the publish window
        # (verdicts go to kselftest.txt beside during.txt; they are reported, never a gate).
        sys.path.insert(0, str(ROOT/'experiments/correctness/kselftest'))
        import run as kselftest
        binaries = kselftest.build()
        for path in binaries:
            selftests['kst/'+kselftest.label(path)] = path
            name = kselftest.label(path)
            workload += ('( cd /tmp; /bin/busybox timeout %d /kst/%s > /tmp/kst.out 2>&1; echo "%s $?" >> /output/kselftest.txt )\n'
                         % (args.kselftest_timeout, name, name))
    # The symbol table of the guest while the programs are published names their JIT images.
    workload += '/bin/busybox cat /proc/kallsyms > /output/kallsyms\n'
    (raw/'workload.sh').write_text(workload)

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

    # What each arm leaves out, and why, as sets of target functions (exclusions.json).
    left_out = {key: sorted(value) for key, value in EXCLUDED.items()}
    left_out['runtime_hang'] = sorted({line.split('\t')[2] for _, lines, _ in cut for line in lines if line.split('\t')[2] in hangs})
    left_out['aot_outside_core_text'] = sorted({line.split('\t')[2] for _, lines, _ in cut for line in lines
                                              if not resident(line.split('\t')[2])})
    (raw/'exclusions.json').write_text(json.dumps(left_out, indent=1)+'\n')

    if args.exclusions_only:
        return

    retained = resumable_pieces(raw) if args.resume else set()

    def execute(job, timeout=0):
        arm, label, lines, files = job
        kernel, mode = ARMS[arm]
        work = raw/arm/('work-'+label)
        work.mkdir(parents=True, exist_ok=True)
        (work/'image.tsv').write_text('\n'.join(lines)+'\n')
        supplied = {'workload.sh': raw/'workload.sh'}
        if arm == 'native':
            supplied.update(selftests)
        if mode:
            supplied['cand/image-link'] = args.image_link
            supplied.update(selftests)
            supplied['cand/image.tsv'] = work/'image.tsv'
            for name, path in files.items():
                supplied['cand/'+name] = path
            if authority:
                supplied['cand/field-authority.tsv'] = authority
        rips, stop = [], threading.Event()
        try:
            # Witness: the instruction pointers of every vCPU, sampled through QMP while the guest
            # runs; a sample inside a published program's JIT image shows it executed.
            with tempfile.TemporaryDirectory(prefix='live-', dir='/var/tmp') as control:
                socket = Path(control)/'qmp'
                sampler = threading.Thread(target=sample_rips, daemon=True,
                                           args=(socket, args.samples, args.sample_delay, rips, stop, args.sample_interval))
                if mode:
                    sampler.start()
                try:
                    # The launch payload is rebuildable scratch (60 MB per
                    # guest); raw keeps only the receipts, which is what the
                    # summary reads.
                    # `timeout_seconds` is the console's *inactivity* bound, so a
                    # guest whose workload keeps talking never trips it. The wall
                    # bound below is what stops a piece that neither publishes nor
                    # goes quiet (measured 2026-11-13: thirty minutes, 0 receipts,
                    # guests at 100% CPU).
                    bound = timeout or args.timeout
                    box = {}
                    def boot():
                        try:
                            guest(work, raw/arm/label, inputs/(kernel+'.bzImage'), supplied,
                                  launch(mode, args.progress), 'run',
                                  memory_mib=GUEST_MIB, timeout_seconds=bound, retire_staging=True,
                                  staging_root=Path(control)/'staging',
                                  function_events=journal,
                                  kernel_args='loglevel=7' if args.only and args.split == 1 else '',
                                  extra_qemu_args=['-qmp', f'unix:{socket},server=on,wait=off'] if mode else [])
                        except BaseException as error:      # noqa: BLE001 - reported by the caller
                            box['error'] = error
                    worker = threading.Thread(target=boot, daemon=True)
                    worker.start()
                    # The guest's own inactivity bound plus its export, and no
                    # more: a piece still running after this is a failed piece,
                    # which the isolation halves like any other failure.
                    worker.join(bound + 60)
                    if worker.is_alive():
                        print('guest wall bound', arm, label, bound + 60, flush=True)
                    elif 'error' in box:
                        raise box['error']
                finally:
                    stop.set()
                    if mode:
                        sampler.join(timeout=30)
                        (raw/arm/label).mkdir(parents=True, exist_ok=True)
                        (raw/arm/label/'rips.txt.gz').write_bytes(gzip.compress(''.join('%x\n' % rip for rip in rips).encode()))
            print(arm, label, 'done', flush=True)
        except Exception as error:
            if not mode:
                raise
            print('guest failed', arm, label, error, flush=True)

    def run(job, timeout=0):
        arm, label, lines, files = job
        if arm == 'runtime':
            lines = [line for line in lines if line.split('\t')[2] not in hangs]
        if arm == 'aot':
            lines = [line for line in lines if resident(line.split('\t')[2])]
        _, mode = ARMS[arm]
        if (arm, label) in retained:
            print('retained', arm, label, flush=True)
        else:
            if args.resume:
                archive_interrupted(raw, arm, label)
            execute((arm, label, lines, files), timeout)
        # A receipt names every planned target even when the loader was killed
        # mid-piece: image_link writes one row per planned entry and labels an
        # entry it never loaded `pipeline_bug`. So naming every target does not
        # say the piece finished, and a killed piece was accepted as healthy and
        # never isolated (measured 17:37: 6 of 14 pieces of batch-000 held
        # `linked 0` with a kernel.log `Out of memory: Killed process ...
        # image-link`, and no `-rest`/`-killer` retry folder appeared).
        # `answered` is the flag that says the loader reached publication.
        if mode and not (healthy(raw/arm/label, lines) and answered(raw/arm/label, lines)):
            # A failing piece is retried in smaller pieces, and every retry of
            # a level is handed to as many guests at once as the memory bound
            # allows (operator, 2026-11-13): recursing one guest at a time made
            # the minimal configuration take seven hours. `pending` collects a
            # level's pieces below; this folder stays as raw evidence.
            #
            # Only a piece that lost evidence is retried: one whose loader
            # reached publication is the evidence for every target it names,
            # even when an object inside it was refused (USECASE 33111e3a39).
            if len(lines) == 1 or args.no_isolate:
                failed.append('%s %s: %s: transaction failed' % (arm, label, lines[0].split('\t')[2]))
                return
            # The guest's own count of what it carried is the capacity it has
            # for this image, so cut the piece into parts of that many objects.
            # Removing only the object it died on left a piece of 133 as 132
            # whole plus the killer alone, one level per object; a 920-entry
            # piece died at load 15 (/var/tmp/tune1) for the same reason.
            capacity = carried(raw/arm/label)
            parts = isolate_parts(lines, capacity or max(1, len(lines)//2))
            if len(parts) == 1 and len(lines) > 1:
                # A piece already at the guest's capacity still died, so the
                # count is an overestimate (a heavier object came later) and
                # halving is the only cut left. Every level must shrink, or a
                # piece that fits the count would recurse on itself forever.
                parts = [lines[:len(lines)//2], lines[len(lines)//2:]]
            for index, part in enumerate(parts):
                # Suffixes must not prefix one another: join_arms takes a leaf
                # to be a folder no other folder starts with, so `part1` would
                # hide `part10`.
                suffix = 'rest' if index == 0 else 'part%02d' % index
                names = set(plan_inputs(part))
                pending.add((arm, label+'-'+suffix, tuple(part),
                             tuple(sorted((n, p) for n, p in files.items() if n in names))))

    # The oracle needs one guest; each linked arm one per batch. An arm this
    # image cannot carry is not run at all, and the reason goes where the
    # report reads it (arms_for).
    arms, skipped = arms_for(tree)
    if skipped:
        (raw/'arm-notes.json').write_text(json.dumps(dict(skipped_arms={'aot': skipped}), indent=2)+'\n')
        print(skipped, flush=True)
    jobs = [('native', cut[0][0], cut[0][1][:1], {})]
    jobs += [(arm, label, lines, files) for arm in arms for label, lines, files in cut]
    if args.only:
        wanted = {tuple(item.split(':')) for item in args.only}
        jobs = [job for job in jobs if any(job[0] == arm and job[1].startswith(batch) for arm, batch in wanted)]
    failed = []
    # Pieces produced by isolating a failed batch. `run` fills it and the drain
    # below submits a whole level at once.
    pending = set()

    def attempt(job):
        # A guest that hangs or aborts proves nothing for its batch; the others still count.
        try:
            # The isolation path carries its files as a sorted tuple so the
            # piece can sit in a set; `run` takes a dict.
            arm, label, lines, files = job
            run((arm, label, list(lines) if isinstance(lines, tuple) else lines,
                 dict(files) if isinstance(files, tuple) else files))
        except Exception as error:
            failed.append('%s %s: %s' % (job[0], job[1], error))
            print('FAILED', job[0], job[1], error, flush=True)

    # One pool for the whole isolation: a level's pieces are submitted together
    # and run at the width free memory allows, so a failing batch's halves (and
    # their halves) are in flight at once instead of one guest at a time.
    from tools.common import memory_jobs
    width = args.workers or memory_jobs(None, per_job_mib=5 * 1024)
    with ThreadPoolExecutor(max_workers=width) as pool:
        for future in [pool.submit(attempt, job) for job in jobs]:
            future.result()
        isolate_levels(pool, attempt, pending)
    (raw/'failed-batches.txt').write_text('\n'.join(failed)+'\n')
    tier_check(raw)
    if args.only:
        return
    join_arms(raw, cut)
    return 0
    print('live transaction complete', flush=True)


def join_arms(raw, cut):
    """Write one arm folder as tools.eval.measure reads it: every leaf joined.

    A piece that wrote no receipt (an OOM-killed loader, 1189) leaves the
    definitions it held unanswered; the leaves that did write one keep their
    own answers (USECASE 33111e3a39). The run files the workload comparison
    needs come from any guest that ran the workload.
    """
    notes = json.loads((raw/'arm-notes.json').read_text()) if (raw/'arm-notes.json').is_file() else {}
    for arm in [arm for arm in ('native', 'runtime', 'aot') if arm not in notes.get('skipped_arms', {})]:
        folder = raw/arm
        # Every batch ran the workload, but a guest that stopped short left no
        # during.txt.gz, so only a folder that has both files can stand for the
        # arm. A plan label is tried first, then any folder with the files.
        present = [label for label, _, _ in cut if all((folder/label/'run'/name).is_file() for name in ('launch.rc.gz', 'during.txt.gz'))]
        present += [path.parent.parent.name for path in sorted(folder.glob('*/run/during.txt.gz'))
                    if (path.parent/'launch.rc.gz').is_file()]
        if present:
            label = present[0]
            shutil.copyfile(folder/label/'run-command.json.gz', folder/'run-command.json.gz')
            (folder/'run').mkdir(exist_ok=True)
            for name in ('launch.rc.gz', 'during.txt.gz'):
                shutil.copyfile(folder/label/'run'/name, folder/'run'/name)
        if arm == 'native':
            continue
        joined, returncode, leaf_receipts, published = None, 0, 0, False
        folders = sorted(path.name for path in folder.glob('batch-*') if path.is_dir())
        leaves = [name for name in folders if not any(other.startswith(name+'-') for other in folders)]
        for leaf in leaves:
            try:
                receipt = read_packed_json(folder/leaf/'run/transaction.json.gz', binary=True)
            except (OSError, ValueError):
                continue
            leaf_receipts += 1
            returncode = returncode or receipt['returncode']
            published = published or bool(receipt.get('publication_attempted'))
            if joined is None:
                joined = dict(receipt)
            else:
                joined['functions'] += receipt['functions']
                for key in ('linked_entries', 'restored_entries', 'pipeline_bugs'):
                    joined[key] = joined.get(key, 0) + receipt.get(key, 0)
                for key in ('publication_error', 'restoration_error'):
                    joined[key] = joined.get(key, 0) or receipt.get(key, 0)
                # Per-definition counts: the first leaf's number would stand
                # for the whole arm.
                joined['function_counts'] = {
                    tier: joined.get('function_counts', {}).get(tier, 0) +
                          receipt.get('function_counts', {}).get(tier, 0)
                    for tier in set(joined.get('function_counts', {})) |
                               set(receipt.get('function_counts', {}))}
        if joined is None:
            continue
        joined['returncode'] = returncode
        joined['leaves'] = leaf_receipts
        # The arm attempted publication when any of its pieces did; a piece
        # killed mid-load says so per definition in its own copy records.
        joined['publication_attempted'] = published
        (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(joined).encode()))

if __name__ == '__main__':
    raise SystemExit(main())
