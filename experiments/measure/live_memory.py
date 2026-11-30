"""What one image load leaves in the guest kernel, and whether it returns.

The live transaction's own guests die at `link.rc 137` with the guest's
`slab_unreclaimable` standing at about 5.7 GiB of a 6 GiB guest while the
loader holds 13 MiB (raw/case1/20261117/sample-live). Two readings separate
the causes, and this script takes both in one guest:

  n-way  one `image-link` per plan, each loading one object and exiting, with
         /proc/meminfo and /proc/vmallocinfo taken before and after it. Memory
         that does not return when the loader exits was never released by the
         kernel, so cutting the transaction into smaller pieces cannot help.
  kept   one `image-link` per plan for several plans in sequence, which is what
         the transaction does: every loaded program is held until the end.

`vmallocinfo` names the caller of every vmalloc area, so the growth is
attributed without CONFIG_SLUB_DEBUG (this image sets CONFIG_SLUB_TINY, which
removes /proc/slabinfo and /sys/kernel/slab).

usage:
  python3 experiments/measure/live_memory.py --tree T --raw RAW --objects 8
"""
import argparse
import gzip
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.toolchain import HOME as TOOLCHAIN_HOME  # noqa: E402
from tools.common import thread_map, write_csv  # noqa: E402

MEMINFO = ('/bin/busybox grep -E "^(MemFree|MemAvailable|Slab|SUnreclaim|SReclaimable|'
           'VmallocUsed|VmallocTotal|KernelStack|PageTables):" /proc/meminfo')


def plans(tree, count, loads=None, tier=None):
    """One plan per object: the export's first `count`, or its heaviest bodies.

    `loads` is a prior raw `run/link.out`: its `loaded` rows carry each
    definition's execution tier and JIT length. `tier=verified` keeps only the
    bodies that met the verifier, which is where a load's memory goes; the
    image's trusted loads skip it. A whole-image batch is mostly verified, so
    its cost per load belongs to those bodies, not to the smallest ones
    (six trivial bodies add 292 kB of slab together) and not to a trusted
    body's JIT length (12904's heaviest four were all trusted).
    """
    batch = 'batch-000'
    known = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    lines = (tree/'inputs/export'/batch/'image.tsv').read_text().splitlines()
    by_name = {}
    for line in lines:
        by_name.setdefault(line.split('\t')[2], line)
    order = list(by_name)
    if loads:
        size = {}
        for row in loads.splitlines():
            part = row.split('\t')
            if part[0] != 'loaded' or len(part) < 5:
                continue
            if tier and part[2] != tier:
                continue
            size[part[1]] = int(part[4])
        order = sorted((name for name in order if name in size), key=lambda name: -size[name])
    result = []
    for name in order:
        fields = by_name[name].split('\t')
        result.append((by_name[name], {n: known[n] for n in (fields[0], fields[4]) if n != '-'}))
        if count and len(result) == count:
            break
    return result


def launch(rounds, kept, many=0, idle=0, hold=0):
    """Load plans alone, then several in one loader, then `many` in one loader.

    A single loader over `many` plans is the shape the whole-image transaction
    has. Its memory is sampled every two seconds while it runs, because the
    loaded programs are freed when it exits.
    """
    body = ['exec 2>/output/controller.stderr',
            '/bin/busybox ln -s busybox /bin/sh',
            '/bin/busybox mkdir -p /dev /proc /sys',
            '/bin/busybox mount -t proc proc /proc',
            '/bin/busybox mount -t sysfs sysfs /sys',
            '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup',
            '/bin/busybox mkdir -p /sys/fs/cgroup/a',
            'echo "slabinfo: $(/bin/busybox ls /proc/slabinfo 2>&1)" > /output/present.txt',
            'echo "slab-dir: $(/bin/busybox ls /sys/kernel/slab 2>&1 | /bin/busybox head -c 200)" >> /output/present.txt',
            'echo "prog-load: $(/bin/busybox cat /proc/sys/kernel/unprivileged_bpf_disabled 2>&1)" >> /output/present.txt',
            'snap() { echo "== $1" >> /output/meminfo.txt; ' + MEMINFO + ' >> /output/meminfo.txt; '
            '  /bin/busybox cp /proc/vmallocinfo /output/vmallocinfo-$1.txt; }',
            'snap before']
    if idle:
        # A guest that loads nothing: growth here is the kernel's own, and a
        # flat line here means every byte the rounds add belongs to a load.
        body.append('( while :; do echo "slab $(/bin/busybox date +%s) '
                    "$(/bin/busybox awk '/^SUnreclaim/ {u=$2} /^MemFree/ {f=$2} END {print u, f}' /proc/meminfo)"
                    '" >> /output/samples.txt; /bin/busybox sleep 2; done ) &')
        body.append('sampler=$!')
        body.append(f'/bin/busybox sleep {idle}')
        body.append('snap after-idle; /bin/busybox kill $sampler')
    for index in range(rounds):
        body.append(f'/cand/image-link --result /output/st-{index}.json --cgroup /sys/fs/cgroup/a '
                    f'/cand/plan-{index}.tsv -- /bin/busybox true > /output/link-{index}.out 2>&1')
        body.append(f'echo "rc={index} $?" >> /output/meminfo.txt')
        body.append(f'/bin/busybox sleep 1; snap after-{index}')
    if many:
        # 0.2 s, not 2 s: a load of a few dozen bodies finishes in about a
        # second, so a 2 s sampler reads the baseline and then the released
        # state and never the held peak — which is what made N<=16 look free.
        body.append('( peak=0; round=0; while :; do '
                    "u=$(/bin/busybox awk '/^SUnreclaim/ {u=$2} /^MemFree/ {f=$2} END {print u, f}' /proc/meminfo); "
                    'echo "slab $(/bin/busybox date +%s) $u" >> /output/samples.txt; '
                    'u=${u%% *}; '
                    'if [ "$u" -gt "$peak" ]; then peak=$u; round=$((round+1)); '
                    '/bin/busybox cp /proc/vmallocinfo /output/peak-$round.tmp; '
                    '/bin/busybox mv /output/peak-$round.tmp /output/vmallocinfo-peak-$round.txt; '
                    'fi; /bin/busybox sleep 0.2; done ) &')
        body.append('sampler=$!')
        body.append('/cand/image-link --result /output/many.json --cgroup /sys/fs/cgroup/a '
                    '/cand/many.tsv -- /bin/busybox true > /output/many.out 2>&1')
        body.append('echo "rc=many $?" >> /output/meminfo.txt')
        body.append('snap after-many')
        if hold:
            # A short load finishes inside one 2 s sampling interval, so the
            # sampler's only reading would be the pre-load baseline. Holding
            # the loader open past the interval is what makes the peak a
            # measurement rather than a race.
            body.append(f'/bin/busybox sleep {hold}')
            body.append('snap after-hold')
        body.append('/bin/busybox kill $sampler')
    return '\n'.join(body) + '\n'


def boot_memory_record(path):
    """Linux's early boot accounting is separate from post-boot meminfo."""
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw).decode(errors='replace')
    match = re.search(r'Memory: (\d+)K/(\d+)K available \(([^\n]+)\)', text)
    result = dict(kernel_log=str(path), boot_available_kib=None, boot_total_kib=None,
                  boot_reserved_kib=None, post_boot_memfree_kib=None,
                  post_boot_memavailable_kib=None, post_boot_status='unrecorded: no post-boot meminfo snapshot')
    if match:
        result.update(boot_available_kib=int(match[1]), boot_total_kib=int(match[2]))
        reserved = re.search(r'(\d+)K reserved', match[3])
        result['boot_reserved_kib'] = int(reserved[1]) if reserved else None
    return result


def report_boot_records(config, out):
    """Read retained image observations and boot logs, never mutable images."""
    spec = json.loads(config.read_text())
    out.mkdir(parents=True, exist_ok=True)
    def one(cohort):
        observed = json.loads(Path(cohort['image_observations']).read_text()) if cohort.get('image_observations') else {}
        if 'artifacts' in observed:
            observed = {r['path']: r for r in observed['artifacts']}
        if cohort.get('later_observations'):
            observed = cohort['later_observations']
        sizes, boots = [], []
        for arm in ('native', 'aot'):
            for artifact in ('bzImage', 'vmlinux'):
                named = cohort['tree']+'/inputs/'+arm+'.'+artifact
                fact = observed.get(named, {})
                sizes.append(dict(rung=cohort['rung'], arm=arm, artifact=artifact,
                    bytes=fact.get('bytes'), mtime_ns=fact.get('mtime_ns'),
                    observation_scope=cohort['observation_scope']))
            boots.append(dict(rung=cohort['rung'], arm=arm,
                              **boot_memory_record(Path(cohort['kernel_logs'][arm]))))
        comparisons = []
        for artifact in ('bzImage', 'vmlinux'):
            pair = {r['arm']: r['bytes'] for r in sizes if r['artifact'] == artifact}
            comparable = cohort.get('paired_observations', False) and all(pair.values())
            comparisons.append(dict(rung=cohort['rung'], artifact=artifact,
                native_bytes=pair['native'], aot_bytes=pair['aot'],
                aot_over_native=(pair['aot']/pair['native'] if comparable else None),
                paired_observations=bool(comparable), observation_scope=cohort['observation_scope']))
        return sizes, boots, comparisons
    with thread_map(one, spec['cohorts']) as results:
        results = list(results)
    for name, index in (('image-sizes', 0), ('boot-memory', 1), ('image-comparison', 2)):
        write_csv(out/(name+'.csv'), [r for result in results for r in result[index]])
    summary = dict(config=str(config), cohorts=len(results),
        post_boot_memory='unrecorded in supplied boot records',
        early_boot_memory='Linux Memory: line; not a post-boot footprint',
        host_qemu_memory='not used as guest kernel memory')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--boot-records', type=Path, help='host-only report from retained boot records')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--objects', type=int, default=8,
                        help='plans taken from the batch (0 takes all of it)')
    parser.add_argument('--kept', type=int, default=8, help='plans loaded by one loader afterwards (0 skips)')
    parser.add_argument('--image', default='aot', choices=('aot', 'native'))
    parser.add_argument('--memory-mib', type=int, default=6144)
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--loads', type=Path,
                        help='a prior raw run/link.out whose loaded rows order the plans by JIT length')
    parser.add_argument('--hold', type=int, default=0,
                        help='seconds to keep the final loader open after it loads, '
                             'so the 2 s sampler sees the held peak')
    parser.add_argument('--idle', type=int, default=0,
                        help='seconds sampled with no loader running, before the rounds')
    parser.add_argument('--many', type=int, default=0,
                        help='plans one final loader loads, sampled while it runs')
    parser.add_argument('--plan-last', type=int, default=0,
                        help='with --plan, take the plan\'s last N lines (image-link loads a plan from its end)')
    parser.add_argument('--plan', type=Path,
                        help='use this image.tsv as the one plan, unchanged (the batch as the transaction runs it)')
    parser.add_argument('--tier', choices=('verified', 'trusted'),
                        help='keep only bodies the loader reports at this execution tier')
    parser.add_argument('--image-link', type=Path,
                        default=TOOLCHAIN_HOME/'llvm-bpf/bin/image-link')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(boot_records=str(args.boot_records), out=str(args.raw))))
        return
    if args.boot_records:
        print(json.dumps(report_boot_records(args.boot_records, args.raw)))
        return
    tree, raw = args.tree.resolve(), args.raw.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    loads = None
    if args.loads:
        raw_loads = args.loads.read_bytes()
        loads = (gzip.decompress(raw_loads) if raw_loads[:2] == b'\x1f\x8b' else raw_loads).decode()
    if not loads:
        (raw/'order.txt').write_text('export order\n')
    rounds = args.objects
    chosen = plans(tree, args.objects, loads, args.tier)
    files = {'cand/image-link': args.image_link}
    if args.plan:
        # The transaction's own plan, verbatim: every entry of the batch, with
        # the object and frame file each line names. Nothing is filtered, so
        # what the loader does with these lines is what the live batch does.
        # `--objects N` takes the plan's first N lines as the rounds, so each
        # entry's cost is measured with one loader holding only that entry.
        known = json.loads((tree/'inputs/prepared/export/files.json').read_text())
        lines = args.plan.read_text().splitlines()
        if args.plan_last:
            lines = lines[-args.plan_last:]
        (raw/'plan-full.tsv').write_text('\n'.join(lines)+'\n')
        files['cand/plan-full.tsv'] = raw/'plan-full.tsv'
        for line in lines:
            for name in (line.split('\t')[0], line.split('\t')[4]):
                if name != '-' and name in known:
                    files['cand/'+name] = known[name]
        if args.many:
            (raw/'many.tsv').write_text('\n'.join(lines[:args.objects or None])+'\n')
            files['cand/many.tsv'] = raw/'many.tsv'
        rounds = 0
        chosen = []
        for line in lines[:args.objects]:
            fields = line.split('\t')
            chosen.append((line, {n: known[n] for n in (fields[0], fields[4])
                                  if n != '-' and n in known}))
        rounds = len(chosen)
    for index, (line, objects) in enumerate(chosen):
        (raw/f'plan-{index}.tsv').write_text(line+'\n')
        files[f'cand/plan-{index}.tsv'] = raw/f'plan-{index}.tsv'
        files.update({'cand/'+name: path for name, path in objects.items()})
    if args.kept:
        lines = '\n'.join(line for line, _ in chosen[:args.kept])+'\n'
        (raw/'kept.tsv').write_text(lines)
        files['cand/kept.tsv'] = raw/'kept.tsv'
    if args.many and chosen and not args.plan:
        lines = '\n'.join(line for line, _ in chosen)+'\n'
        (raw/'many.tsv').write_text(lines)
        files['cand/many.tsv'] = raw/'many.tsv'
    authority = json.loads((tree/'inputs/prepared/export/files.json').read_text()).get('field-authority.tsv')
    if authority:
        files['cand/field-authority.tsv'] = Path(authority)
    with tempfile.TemporaryDirectory(prefix='live-mem-', dir='/var/tmp') as scratch:
        scratch = Path(scratch)
        guest(scratch/'work', raw, tree/'inputs'/(args.image+'.bzImage'), files,
              launch(rounds, args.kept, args.many, args.idle, args.hold), 'run', memory_mib=args.memory_mib,
              timeout_seconds=args.timeout, retire_staging=True, staging_root=scratch)
    print('memory probe complete', flush=True)


if __name__ == '__main__':
    main()
