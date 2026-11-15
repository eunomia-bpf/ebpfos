"""Replace one holder's whole closure live on the compiled image, then roll back.

The guest boots the tree's compiled isolation image (inputs/aot.bzImage, the
inputs/aot.vmlinux link) and starts the unmodified BusyBox application
(workload.sh: ext4 file activity and one loopback TCP stream). For each
round it publishes the baseline, then the candidate version of the holder
(version.py) through the existing entry-replacement transaction, image-link
with every method in one plan, and lets image-link restore the compiled
image's original entries when the phase command ends. The application keeps
running throughout; snapshots record its PIDs, start times, socket and file
descriptors and progress counters before, during and after every switch.
With --witness, a QEMU hardware breakpoint on each loaded method's JIT
address records whether that version's code executed during the phase.

usage (queue: python3 -m tools.jobs submit --kvm --lane COORD -- ...):
  python3 experiments/usecases/component-composition/live.py --tree T \
      --versions DIR --run NAME [--rounds 2] [--hold 5] [--witness]
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.observation import JitObservation  # noqa: E402
from tools.toolchain import path as tool_path  # noqa: E402

SNAP = r'''bb=/bin/busybox
{
 echo "uptime $($bb cat /proc/uptime)"
 echo "stream $($bb cat /stream)"
 echo "rounds $($bb cat /progress)"
 for pid in $($bb cat /pids); do
  echo "stat $($bb cat /proc/$pid/stat)"
  for fd in /proc/$pid/fd/*; do echo "fd $pid ${fd##*/} $($bb readlink $fd)"; done
 done
} > "/output/$1.snap" 2>&1
'''

PHASE = r'''set -eu
phase=$1 log=$2 witness=$3 hold=$4
bb=/bin/busybox
$bb printf 'COMPOSE_PHASE %s\n' "$phase" > /dev/ttyS0
$bb sh /snap.sh "$phase-start"
if [ "$witness" = 1 ]; then
 ordinal=0
 while IFS="$($bb printf '\t')" read -r kind program id address length identity rc; do
  [ "$kind" = jit ] || continue
  [ "$rc" = 0 ] || continue
  ordinal=$((ordinal + 1))
  $bb printf 'COMPOSE_WITNESS_BEGIN %s %s %s %s %s %s %s\n' "$ordinal" "$program" "$id" "$address" "$length" "$identity" "$$" > /dev/ttyS0
  read -r reply < /dev/ttyS0
  [ "$reply" = COMPOSE_WITNESS_GO ]
  $bb sleep 2
  $bb printf 'COMPOSE_WITNESS_DONE\n' > /dev/ttyS0
  read -r reply < /dev/ttyS0
  [ "$reply" = COMPOSE_WITNESS_RELEASE ]
 done < "$log"
fi
$bb sleep "$hold"
$bb sh /snap.sh "$phase-end"
'''


def launch(rounds, hold, witness):
    script = r'''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
$bb ln -s busybox /bin/sh
$bb stty -F /dev/ttyS0 raw -echo
$bb mkdir -p /data
$bb losetup /dev/loop0 /disk.img
$bb mount -t ext4 /dev/loop0 /data
$bb ifconfig lo 127.0.0.1 up
$bb uname -a > /output/uname
$bb sh /workload.sh /data 0 /stop > /output/application.out 2> /output/application.err &
app=$!
while [ ! -s /stream ] || [ ! -s /progress ] || [ ! -s /pids ]; do $bb usleep 100000; done
$bb sh /snap.sh compiled-before
set +e
'''
    for index in range(rounds):
        for version in ('baseline', 'candidate'):
            phase = f'{version}-{index}'
            script += (f'/image-link --result /output/{phase}.transaction.json --jit-metadata '
                       f'/{version}/image.tsv -- $bb sh /phase.sh {phase} /output/{phase}.loader.log '
                       f'{int(witness)} {hold} > /output/{phase}.loader.log 2> /output/{phase}.loader.stderr\n'
                       f'echo $? > /output/{phase}.loader.rc\n'
                       f'$bb printf "COMPOSE_LOADER %s %s\\n" {phase} "$($bb cat /output/{phase}.loader.rc)" > /dev/ttyS0\n'
                       f'$bb tail -n 5 /output/{phase}.loader.stderr > /dev/ttyS0\n'
                       f'$bb sh /snap.sh rollback-{phase}\n$bb sleep 1\n')
    if witness:
        script += r'''$bb printf 'COMPOSE_WITNESS_CLOSE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
'''
    script += r'''$bb sh /snap.sh compiled-after
$bb touch /stop
wait $app
echo $? > /output/application.rc
$bb umount /data
$bb losetup -d /dev/loop0
'''
    return script


def snapshot(text):
    """PIDs with start times, descriptors and counters of one snapshot."""
    result = dict(stats={}, fds={}, stream=None, rounds=None, uptime=None)
    for line in text.splitlines():
        kind, _, rest = line.partition(' ')
        if kind == 'stat' and ') ' in rest:
            pid = int(rest.split(' ', 1)[0])
            fields = rest.rsplit(') ', 1)[1].split()
            result['stats'][pid] = dict(state=fields[0], start_ticks=int(fields[19]))
        elif kind == 'fd':
            pid, fd, target = rest.split(' ', 2)
            result['fds'][f'{pid}/{fd}'] = target
        elif kind in ('stream', 'rounds') and rest.strip().isdigit():
            result[kind] = int(rest)
        elif kind == 'uptime':
            result['uptime'] = float(rest.split()[0])
    return result


def analyze(out, rounds):
    def read(name):
        path = out/'guest'/(name+'.gz')
        return gzip.decompress(path.read_bytes()).decode(errors='replace') if path.is_file() else None
    first = snapshot(read('compiled-before.snap'))
    phases, rows = [], []
    for index in range(rounds):
        for version in ('baseline', 'candidate'):
            phases.append((f'{version}-{index}', version))
    witness = json.loads((out/'witness.json').read_text()) if (out/'witness.json').is_file() else []
    by_phase = {}
    for row in witness:
        by_phase.setdefault(row.get('composition_phase'), []).append(row)
    previous = first
    for phase, version in phases:
        transaction = json.loads(read(phase+'.transaction.json') or '{}')
        control = {}
        for line in (read(phase+'.loader.log') or '').splitlines():
            fields = line.split('\t')
            if fields[0] == 'control_ns' and len(fields) == 3:
                control.setdefault(fields[1], []).append(int(fields[2]))
        snaps = {name: snapshot(read(f'{name}.snap') or '') for name in
                 (f'{phase}-start', f'{phase}-end', f'rollback-{phase}')}
        def sockets(snap):
            return {key: value for key, value in snap['fds'].items() if 'socket:' in value}
        same = bool(first['stats']) and all(
            {pid: stat['start_ticks'] for pid, stat in snap['stats'].items()} ==
            {pid: stat['start_ticks'] for pid, stat in first['stats'].items()} and
            sockets(snap) == sockets(first) for snap in snaps.values())
        hits = by_phase.get(phase, [])
        start, end, back = snaps[f'{phase}-start'], snaps[f'{phase}-end'], snaps[f'rollback-{phase}']
        rows.append(dict(
            phase=phase, version=version, loader_rc=(read(phase+'.loader.rc') or '').strip(),
            linked_entries=transaction.get('linked_entries'), restored_entries=transaction.get('restored_entries'),
            publication_error=transaction.get('publication_error'),
            restoration_error=transaction.get('restoration_error'),
            publish_control_ns=';'.join(f'{key}={value}' for key, values in sorted(control.items())
                                        for value in values),
            methods_observed=len(hits), methods_executed=sum(bool(row.get('hardware_hit')) for row in hits),
            executed_methods=';'.join(row.get('participant', '') for row in hits if row.get('hardware_hit')),
            same_processes_and_sockets=same,
            stream_blocks_before=previous['stream'], stream_blocks_published_start=start['stream'],
            stream_blocks_published_end=end['stream'], stream_blocks_after_rollback=back['stream'],
            file_rounds_published_start=start['rounds'], file_rounds_published_end=end['rounds'],
            file_rounds_after_rollback=back['rounds']))
        previous = back
    last = snapshot(read('compiled-after.snap') or '')
    result = dict(
        image='inputs/aot.bzImage', launch_rc=(read('launch.rc') or '').strip(),
        application_rc=(read('application.rc') or '').strip(),
        application_stderr=read('application.err'), application_stdout=read('application.out'),
        controller_stderr=read('controller.stderr'), processes=first['stats'],
        sockets={key: value for key, value in first['fds'].items() if 'socket:' in value},
        stream_blocks=dict(before=first['stream'], after=last['stream']),
        file_rounds=dict(before=first['rounds'], after=last['rounds']), phases=rows)
    (out/'observations.json').write_text(json.dumps(result, indent=2)+'\n')
    with (out/'live.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--versions', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--rounds', type=int, default=2)
    parser.add_argument('--hold', type=int, default=5)
    parser.add_argument('--witness', action='store_true')
    args = parser.parse_args()
    tree = args.tree.resolve()
    # The loader comes from this checkout. The tree's own toolchain/ copy went
    # stale and then unbuildable (its CMake cache names a pipeline/kernel path
    # that no longer exists), so ask tools.toolchain for the built binary: it
    # rebuilds from these sources when they moved, which a cached tree copy does
    # not.
    loader = tool_path('image-link')
    out = tree/'raw/components'/args.run
    out.mkdir(parents=True, exist_ok=True)
    work = tree/'raw/components/staging-live'
    work.mkdir(parents=True, exist_ok=True)
    (out/'snap.sh').write_text(SNAP)
    (out/'phase.sh').write_text(PHASE)
    files = {'image-link': loader,
             'disk.img': tree/'inputs/workloads/e7/lower.img',
             'workload.sh': Path(__file__).with_name('workload.sh'),
             'snap.sh': out/'snap.sh', 'phase.sh': out/'phase.sh'}
    for version in ('baseline', 'candidate'):
        for name, path in json.loads((args.versions/version/'files.json').read_text()).items():
            files[version+'/'+name] = Path(path)
    script = launch(args.rounds, args.hold, args.witness)
    (out/'launch.sh').write_text(script)
    (out/'versions.json').write_text((args.versions/'versions.json').read_text())
    observer = JitObservation(work/'gdb', out) if args.witness else None
    buffer, active = b'', ''

    def serial(process, data):
        nonlocal buffer, active
        buffer += data
        while b'\n' in buffer:
            line, buffer = buffer.split(b'\n', 1)
            line = line.strip().decode(errors='replace')
            # Firmware escapes can precede the first marker on its line.
            line = line[line.find('COMPOSE_'):] if 'COMPOSE_' in line else line
            reply = None
            if line.startswith('COMPOSE_PHASE '):
                active = line.split()[1]
            elif line.startswith('COMPOSE_WITNESS_BEGIN '):
                observer.begin(line.split()[1:])
                observer.row['composition_phase'] = active
                reply = b'COMPOSE_WITNESS_GO\n'
            elif line == 'COMPOSE_WITNESS_DONE':
                observer.end()
                reply = b'COMPOSE_WITNESS_RELEASE\n'
            elif line == 'COMPOSE_WITNESS_CLOSE':
                if observer.sock is not None:
                    observer.close()
                reply = b'COMPOSE_WITNESS_CLOSED\n'
            if reply:
                process.stdin.write(reply)
                process.stdin.flush()
    extra = ('-gdb', 'unix:'+str(observer.path)+',server=on,wait=off') if observer else ()
    try:
        guest(work, out, tree/'inputs/aot.bzImage', files, script, 'guest', memory_mib=4096,
              retire_staging=True, on_serial=serial, extra_qemu_args=extra, timeout_seconds=1800)
        result = analyze(out, args.rounds)
    except Exception as error:
        (out/'failure.json').write_text(json.dumps(dict(error=str(error)), indent=2)+'\n')
        raise
    keys = ('phase', 'loader_rc', 'linked_entries', 'restored_entries', 'methods_executed',
            'same_processes_and_sockets')
    print(json.dumps(dict(observations=str(out/'observations.json'), launch_rc=result['launch_rc'],
                          application_rc=result['application_rc'],
                          phases=[{key: row[key] for key in keys} for row in result['phases']])),
          flush=True)


if __name__ == '__main__':
    main()
