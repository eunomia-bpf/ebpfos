"""The agent case study: a real build workload with the agent's own variants live.

One AOT guest runs a real project's `make` repeatedly, under a publication that
changes methods the build path executes. Each phase records

- `task_ns`: the build's own wall time inside the guest, CLOCK_MONOTONIC around
  the make invocations, measured in `build-workload/buildctl.c`, and
- the deterministic observable: the program the build produced answers a round
  trip through the client it also produced.

Phases: one `plain` with the image's own bodies, then per component a
`published-<f>` with the agent's body published for the agent's own cgroup and a
`rolledback-<f>` after the link is detached. The controller's build runs inside
the agent cgroup, so a publication for that cgroup reaches it. A peer process
builds the same project in a sibling cgroup for the whole run, so a phase's
difference is not the machine going quiet.

The build root (compiler, headers, source) is staged once by `stage.py`; the
guest unpacks it, mounts /sys, /proc, /dev and /output into it, and runs the
controller inside it so the compiler's own absolute paths resolve.

usage: python3 run.py --tree T --run NAME [--components a,b] [--witness]
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.toolchain import path as tool_path          # noqa: E402
from tools.kvm_guest import guest                      # noqa: E402

HERE = Path(__file__).resolve().parent
DEFAULT_PAIR = 'raw/components/pair-four-refresh-20261116/pair.json'

# The methods of the four-family pair, one per family.
COMPONENTS = ('function:filemap_get_entry', 'function:alloc_pid',
              'function:inet_hash_connect', 'function:loop_add')

HOLD = r'''#!/bin/sh
touch /output/hold-ready
while [ ! -f /output/release ]; do sleep 0.05; done
'''

CONTROLLER = r'''#!/bin/sh
set -u
printf 'phase\tcomponent\ttask_ns\tbuilt\tobserved\n' > /output/tasks.tsv
: > /output/links.tsv

# The measured build runs in the agent scope, so a publication for that scope
# reaches it. The peer builds in a sibling scope for the whole run.
echo $$ > /sys/fs/cgroup/agent/cgroup.procs
(
  echo $$ > /sys/fs/cgroup/peer/cgroup.procs
  # One name: each peer build unpacks over the previous one's tree, so a long
  # run keeps one work tree instead of filling the guest's tmpfs.
  while [ ! -f /output/peer-stop ]; do
    /buildctl peer >> /output/peer.tsv 2>> /output/peer.stderr
  done
) > /dev/null 2>&1 &

build_phase () {
  /buildctl "$1" >> /output/tasks.tsv 2>> /output/controller.stderr
}

build_phase plain

for component in COMPONENTS; do
  short=${component#function:}
  rm -f /output/hold-ready /output/release
  # A plan names its objects relative to itself and the loader resolves them
  # from its own working directory, so the package directory is the cwd.
  ( cd "/changed/$short" && /image-link --result "/output/tx-$short.json" \
      --jit-metadata --cgroup /sys/fs/cgroup/agent image.tsv -- /hold.sh ) \
      > "/output/link-$short.published.log" 2>&1 &
  linkpid=$!
  # The build starts only once the loader reports the link live.
  i=0
  while [ ! -f /output/hold-ready ] && [ $i -lt 1200 ]; do sleep 0.1; i=$((i+1)); done
  printf 'published-%s\t%s\thold_ready=%s\n' "$short" "$short" \
      "$( [ -f /output/hold-ready ] && echo yes || echo no )" >> /output/links.tsv
  build_phase "published-$short"
  touch /output/release
  # The loader detaches its own link when the held command returns, so the
  # phase after this one runs with the image's bodies restored by that exit.
  wait $linkpid
  printf 'rolledback-%s\t%s\tloader_rc=%s\n' "$short" "$short" "$?" >> /output/links.tsv
  build_phase "rolledback-$short"
done
touch /output/peer-stop
sleep 2
echo AGENT_BUILD_DONE
'''


def pair_components(pair, wanted):
    chosen = []
    for entry in pair['components']:
        if entry['holder'] not in wanted:
            continue
        chosen.append((entry['holder'],
                       Path(next(v for v in entry['versions']
                                 if v['release'] == 'agent')['candidate'])))
    return chosen


def package_files(directory):
    """The package's own file list, as the producer wrote it.

    A plan names its object and frame table, but the loader also reads
    `functions.tsv` and `operations.tsv` beside it, and a package that carries
    only the two the plan names fails at its first load. `files.json` is what
    the producer records as the package's inputs, so it is what travels.
    """
    listing = json.loads((directory / 'files.json').read_text())
    names = {'image.tsv': directory / 'image.tsv'}
    for name, path in listing.items():
        base = 'image.tsv' if name.startswith('image.tsv') else Path(path).name
        names[base] = Path(path)
    return {n: p for n, p in names.items() if p.is_file()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--pair', type=Path, default=None)
    parser.add_argument('--components', default=','.join(COMPONENTS))
    parser.add_argument('--memory', type=int, default=8192)
    parser.add_argument('--seconds', type=int, default=3000)
    parser.add_argument('--witness', action='store_true')
    args = parser.parse_args()

    tree = args.tree.resolve()
    out = tree / 'raw/components' / args.run
    out.mkdir(parents=True, exist_ok=True)
    stage = tree / 'inputs/workloads/agent-build'
    pair = json.loads((args.pair or tree / DEFAULT_PAIR).read_text())
    wanted = [c.strip() for c in args.components.split(',') if c.strip()]
    chosen = pair_components(pair, wanted)
    if len(chosen) != len(wanted):
        raise SystemExit('pair holds %s, wanted %s' % ([c[0] for c in chosen], wanted))

    controller = stage / 'buildctl'
    if not controller.is_file():
        subprocess.run(['cc', '-O2', '-static', '-Wall', '-Werror', '-o', str(controller),
                        str(HERE / 'buildctl.c')], check=True)
    rootfs = stage / 'rootfs.tar.gz'
    if not rootfs.is_file():
        raise SystemExit('%s is missing; run stage.py first' % rootfs)

    (out / 'hold.sh').write_text(HOLD)
    run_script = CONTROLLER.replace('COMPONENTS', ' '.join(c[0] for c in chosen))
    (out / 'run.sh').write_text(run_script)
    subprocess.run(['sh', '-n'], input=run_script, text=True, check=True)

    files = {'rootfs.tar.gz': rootfs, 'buildctl': controller,
             'image-link': tool_path('image-link'),
             'hold.sh': out / 'hold.sh', 'run.sh': out / 'run.sh'}
    for holder, directory in chosen:
        short = holder.split(':', 1)[1]
        for name, path in package_files(directory).items():
            files['changed/%s/%s' % (short, name)] = path

    launch = r'''#!/bin/busybox sh
set -u
# The initramfs has no /mnt; the build root travels as one tar and is unpacked
# onto tmpfs so its make runs on RAM rather than on the initramfs.
/bin/busybox mkdir -p /mnt
/bin/busybox mount -t tmpfs none /mnt || exit 89
/bin/busybox mkdir -p /mnt/rootfs
/bin/busybox tar -xzf /rootfs.tar.gz -C /mnt/rootfs || exit 90
/bin/busybox cp /buildctl /image-link /hold.sh /run.sh /mnt/rootfs/ || exit 91
/bin/busybox chmod 0755 /mnt/rootfs/buildctl /mnt/rootfs/image-link /mnt/rootfs/hold.sh /mnt/rootfs/run.sh
/bin/busybox cp -r /changed /mnt/rootfs/changed || exit 92
/bin/busybox mkdir -p /mnt/rootfs/output
# cgroup2 first, so the bind of /sys carries one hierarchy into the root and a
# scope directory made here is the one image-link is handed.
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup || exit 93
/bin/busybox mkdir -p /sys/fs/cgroup/agent /sys/fs/cgroup/peer || exit 94
# rbind, not bind: a plain bind does not carry submounts, so the cgroup2
# hierarchy mounted under /sys/fs/cgroup would be invisible in the root.
/bin/busybox mount --bind /output /mnt/rootfs/output
/bin/busybox mount --rbind /sys /mnt/rootfs/sys
/bin/busybox mount --rbind /proc /mnt/rootfs/proc
/bin/busybox mount --rbind /dev /mnt/rootfs/dev
/bin/busybox chroot /mnt/rootfs /bin/sh /run.sh
/bin/busybox echo "controller_rc=$?" > /output/controller.rc
'''
    (out / 'launch.sh').write_text(launch)
    subprocess.run(['sh', '-n'], input=launch, text=True, check=True)

    observer, extra, watched = None, ('-cpu', 'host'), chosen[0][0].split(':', 1)[1]
    if args.witness:
        from tools.kvm_guest.observation import JitObservation
        observer = JitObservation(out / 'gdb', out)
        extra = (*extra, '-gdb', 'unix:%s,server=on,wait=off' % observer.path)

    def serial(process, data):
        if observer is None:
            return
        text = serial.buffer + data.decode(errors='replace')
        while '\n' in text:
            line, text = text.split('\n', 1)
            fields = line.split()
            if (len(fields) == 7 and fields[0] == 'jit' and fields[6] == '0'
                    and fields[1] == watched):
                observer.begin([1, 'read', fields[2], fields[3], fields[4], fields[5], 0])
        serial.buffer = text
    serial.buffer = ''

    started = time.monotonic()
    try:
        guest(tree / 'raw/components' / (args.run + '-work'), out,
              tree / 'inputs/aot.bzImage', files, launch, args.run,
              memory_mib=args.memory, timeout_seconds=args.seconds,
              extra_qemu_args=extra, on_serial=serial if observer else None)
    finally:
        if observer:
            observer.end()
            observer.close()
            observer.save()

    # The launcher unpacks the export into this label's own directory, one
    # file per member; the guest's /output/tasks.tsv arrives as tasks.tsv.gz.
    tasks = out / args.run / 'tasks.tsv.gz'
    verdict = dict(seconds=round(time.monotonic() - started, 1), phases=0)
    if tasks.is_file():
        import gzip
        # The controller's rows carry a `TASK` tag before the plan's columns
        # (`buildctl.c` prints `TASK\t<phase>\t...`), and the tag is what lets
        # the guest log be read by eye; strip it here rather than in the row.
        rows = []
        for line in gzip.open(tasks, 'rt').read().splitlines():
            fields = line.split('\t')
            if fields[0] != 'TASK' or len(fields) != 5:
                continue
            phase, task_ns, built, observed = fields[1:]
            rows.append(dict(phase=phase, task_ns=task_ns, built=built, observed=observed,
                             component=('image' if phase == 'plain' else
                                        'function:' + phase.split('-', 1)[1])))
        with (out / 'tasks.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=['phase', 'component', 'task_ns',
                                                        'built', 'observed'])
            writer.writeheader()
            writer.writerows(rows)
        verdict['phases'] = len(rows)
        verdict['failed_build'] = [r['phase'] for r in rows if r.get('built') != '0']
        verdict['failed_observable'] = [r['phase'] for r in rows if r.get('observed') != '0']
        verdict['task_ns'] = {r['phase']: int(r['task_ns'])
                              for r in rows if r.get('task_ns', '').isdigit()}
    else:
        verdict['missing'] = str(tasks)
    (out / 'summary.json').write_text(json.dumps(verdict, indent=1) + '\n')
    print(json.dumps(verdict, indent=1))
    return 0 if verdict['phases'] and not verdict.get('failed_build') else 1


if __name__ == '__main__':
    sys.exit(main())