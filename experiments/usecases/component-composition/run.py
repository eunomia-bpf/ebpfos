"""Run one discovered filesystem closure over a continuing unmodified reader."""
import argparse
import csv
import errno
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest
from tools.kvm_guest.observation import JitObservation
from tools.toolchain import path as tool_path  # noqa: E402


# These are guest experiment controllers, never replacement component wrappers.
PHASE = r'''set -eu
phase=$1 app=$2 log=$3 witness=$4
/bin/busybox printf 'COMPOSE_PHASE %s\n' "$phase" > /dev/ttyS0
observe_line() {
 /bin/busybox printf '%s\n' "$1" >> /data/live
 while ! /bin/busybox grep -Fx "$1" /output/application.stdout >/dev/null; do
  kill -0 "$app"
  /bin/busybox sleep 0.01
 done
}
observe_line "$phase"
if [ "$witness" = 1 ] && [ "$log" != - ]; then
 ordinal=0
 while IFS="$(/bin/busybox printf '\t')" read -r kind program id address length identity rc; do
  [ "$kind" = jit ] || continue
  [ "$rc" = 0 ] || continue
  [ "$identity" = btf_function ] || continue
  ordinal=$((ordinal+1))
  /bin/busybox printf 'COMPOSE_WITNESS_BEGIN %s application-and-controller %s %s %s %s %s\n' "$ordinal" "$id" "$address" "$length" "$identity" "$$" > /dev/ttyS0
  read -r reply < /dev/ttyS0
  [ "$reply" = COMPOSE_WITNESS_GO ]
  observe_line "$phase-witness-$ordinal"
  /bin/busybox printf 'COMPOSE_WITNESS_DONE\n' > /dev/ttyS0
  read -r reply < /dev/ttyS0
  [ "$reply" = COMPOSE_WITNESS_RELEASE ]
 done < "$log"
fi
echo "$app" > /sys/module/entry_link_fixture/parameters/objects_pid
/bin/busybox cat /proc/entry_link_objects > "/output/$phase.objects.tsv"
/bin/busybox cat "/proc/$app/stat" > "/output/$phase.task"
for descriptor in /proc/"$app"/fd/*; do
 if [ "$(/bin/busybox readlink "$descriptor")" = /data/live ]; then
  echo "${descriptor##*/}" > "/output/$phase.fd"
 fi
done
'''


def launch(rounds, witness):
    script = r'''exec 2>/output/controller.stderr
set -eu
/bin/busybox ln -s busybox /bin/sh
/bin/busybox stty -F /dev/ttyS0 raw -echo
/bin/busybox mkdir -p /data
/bin/busybox losetup /dev/loop0 /disk.img
/bin/busybox mount -t ext4 /dev/loop0 /data
/bin/busybox insmod /observer.ko
/bin/busybox uname -a > /output/uname
/bin/busybox cat /proc/kallsyms > /output/kallsyms
/bin/busybox > /output/application-version 2>&1 || :
echo initial > /data/live
/bin/busybox tail -f -s 1 /data/live > /output/application.stdout 2> /output/application.stderr &
app=$!
echo "$app" > /output/application.pid
cleanup() {
 result=$?
 trap - EXIT
 set +e
 /bin/busybox cat "/proc/$app/stat" > /output/application-at-teardown.task
 kill -TERM "$app"
 wait "$app"
 echo "$?" > /output/application-teardown.rc
 echo 0 > /sys/module/entry_link_fixture/parameters/objects_pid
 /bin/busybox rmmod entry_link_fixture
 echo "$?" > /output/observer-teardown.rc
 /bin/busybox umount /data
 echo "$?" > /output/filesystem-teardown.rc
 /bin/busybox losetup -d /dev/loop0
 exit "$result"
}
trap cleanup EXIT
/bin/busybox sh /phase.sh native-before "$app" - 0
current_task_offset=
while read -r address kind symbol rest; do
 if [ "$symbol" = current_task ]; then current_task_offset=$address;break;fi
done < /output/kallsyms
application_task=
while read -r pid start task rest; do
 if [ "$pid" = "$app" ]; then application_task=$task;break;fi
done < /output/native-before.objects.tsv
if [ -n "$current_task_offset" ] && [ -n "$application_task" ]; then
 /bin/busybox printf 'COMPOSE_TASK_CONTEXT %s %s %s
' "$current_task_offset" "$application_task" "$app" > /dev/ttyS0
fi
'''
    for index in range(rounds):
        for version in ('baseline', 'candidate'):
            phase = version+'-'+str(index)
            script += (f'/image-link --result /output/{phase}.transaction.json --jit-metadata '
                       f'/{version}/image.tsv -- /bin/busybox sh /phase.sh {phase} "$app" '
                       f'/output/{phase}.loader.log {int(witness)} > /output/{phase}.loader.log '
                       f'2> /output/{phase}.loader.stderr\n')
            script += f'/bin/busybox sh /phase.sh rollback-{phase} "$app" - 0\n'
    if witness:
        script += r'''/bin/busybox printf 'COMPOSE_WITNESS_CLOSE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = COMPOSE_WITNESS_CLOSED ]
'''
    return script


def loader_observations(text):
    control, lookups = {}, []
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'control_ns':
            control[fields[1]] = int(fields[2])
        elif fields[0] == 'program_id_lookup':
            result = int(fields[2])
            lookups.append(dict(program_id=int(fields[1]), query_rc=result,
                reachable=True if result == 0 else False if result == -errno.ENOENT else None))
    return dict(control_ns=control, program_id_lookups=lookups)


def analyze(out, rounds):
    def read(name):
        return gzip.decompress((out/'guest'/(name+'.gz')).read_bytes()).decode()
    phases = ['native-before']
    for index in range(rounds):
        for version in ('baseline', 'candidate'):
            phases.extend([version+'-'+str(index), 'rollback-'+version+'-'+str(index)])
    rows = []
    transcript = read('application.stdout').splitlines()
    original = None
    for phase in phases:
        fd = int(read(phase+'.fd'))
        snapshot = next(row for row in csv.DictReader(
            io.StringIO(read(phase+'.objects.tsv')), delimiter='\t') if int(row['fd']) == fd)
        identity = {name: snapshot[name] for name in
                    ('pid', 'start_ns', 'task', 'mm', 'file', 'inode', 'ino', 'mapping', 'sb', 'dev')}
        if original is None:
            original = identity
        rows.append(dict(phase=phase, fd=fd, identity=identity, same_objects=identity == original,
                         operations=snapshot['ops'], pages=int(snapshot['pages']),
                         marker_count=transcript.count(phase)))
    publications = {}
    for index in range(rounds):
        for version in ('baseline', 'candidate'):
            phase = version+'-'+str(index)
            publications[phase] = json.loads(read(phase+'.transaction.json'))
    application_pid = int(read('application.pid'))
    application_stderr = read('application.stderr')
    loader = {phase: loader_observations(read(phase+'.loader.log')) for phase in publications}
    result = dict(launch_rc=int(read('launch.rc')), phases=rows, publications=publications,
        application_pid=application_pid, application_stderr=application_stderr,
        loader_observations=loader,
        continuing_reader=not application_stderr and all(row['same_objects'] and
            row['marker_count'] == 1 and int(row['identity']['pid']) == application_pid for row in rows),
        publications_restored=all(row['publication_attempted'] and row['returncode'] == 0 and
            row['publication_error'] == row['restoration_error'] == 0 and row['linked_entries'] > 0 and
            row['restored_entries'] == row['linked_entries'] for row in publications.values()),
        scope='One discovered component, global publication, one continuing unmodified BusyBox tail.',
        unresolved=['Per-version application execution evidence and execution of changed member instructions',
                    'Direct interior-call evidence and code reclamation',
                    'Two independent scopes, four component categories and deferred operations',
                    'Shared descriptor transfer semantics and paired workload measurements'])
    witness = out/'witness.json'
    if witness.is_file():
        hits = json.loads(witness.read_text())
        result['execution_observations'] = dict(
            hardware_hits=sum(bool(row.get('hardware_hit')) for row in hits),
            application_hits=sum(bool(row.get('hardware_hit') and row.get('task_matches_application'))
                                 for row in hits),
            other_task_hits=sum(bool(row.get('hardware_hit') and row.get('task_matches_application') is False)
                                for row in hits),
            task_read_failures=[row['task_observer_error'] for row in hits if 'task_observer_error' in row],
            application_hits_by_phase={phase: sum(bool(row.get('hardware_hit') and
                row.get('task_matches_application') and row.get('composition_phase') == phase) for row in hits)
                for phase in publications})
    (out/'observations.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--witness', action='store_true')
    args = parser.parse_args()
    tree = args.tree.resolve()
    prepared = tree/'inputs/usecases/components'
    config = json.loads((prepared/'config.json').read_text())
    out = tree/'raw/components'/args.run
    out.mkdir(parents=True, exist_ok=True)
    work = tree/'raw/components/staging'
    work.mkdir(parents=True, exist_ok=True)
    disk = tree/'inputs/workloads/e7/lower.img'
    subprocess.run(['make', '-f', str(ROOT/'runtime/measure/Makefile'),
                    'T='+str(tree), str(disk)], check=True)
    files = {'image-link': tool_path('image-link'),
             'observer.ko': tree/'runtime-observer/entry_link_fixture.ko', 'disk.img': disk}
    for version in ('baseline', 'candidate'):
        for name, path in json.loads((prepared/version/'files.json').read_text()).items():
            files[version+'/'+name] = Path(path)
    (out/'phase.sh').write_text(PHASE)
    files['phase.sh'] = out/'phase.sh'
    script = launch(config['rounds'], args.witness)
    subprocess.run(['bash', '-n'], input=script+'\n'+PHASE, text=True, check=True)
    (out/'launch.sh').write_text(script)
    (out/'preparation.json').write_text((prepared/'preparation.json').read_text())
    observer = JitObservation(work/'gdb', out) if args.witness else None
    buffer = b''
    active_phase = ''
    def serial(process, data):
        nonlocal buffer, active_phase
        buffer += data
        while b'\n' in buffer:
            line, buffer = buffer.split(b'\n', 1)
            line = line.strip().decode(errors='replace')
            reply = None
            if line.startswith('COMPOSE_PHASE '):
                active_phase = line.split()[1]
            elif line.startswith('COMPOSE_TASK_CONTEXT '):
                if observer:
                    _, offset, task, pid = line.split()
                    observer.task_context = dict(percpu_offset=int(offset, 16),
                        expected_task=int(task, 16), expected_pid=int(pid))
            elif line.startswith('COMPOSE_WITNESS_BEGIN '):
                observer.begin(line.split()[1:])
                observer.row['composition_phase'] = active_phase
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
    subprocess.run(['free', '-g'], check=True)
    extra = ('-gdb', 'unix:'+str(observer.path)+',server=on,wait=off') if observer else ()
    try:
        guest(work, out, tree/'inputs/native.bzImage', files, script, 'guest',
              retire_staging=True, on_serial=serial, extra_qemu_args=extra)
        result = analyze(out, config['rounds'])
    except Exception as error:
        (out/'failure.json').write_text(json.dumps(dict(error=str(error)), indent=2)+'\n')
        raise
    print(json.dumps(dict(observations=str(out/'observations.json'), phases=len(result['phases']),
        continuing_reader=result['continuing_reader'], publications_restored=result['publications_restored'],
        unresolved=result['unresolved'])), flush=True)
    return 0 if result['launch_rc'] == 0 and result['continuing_reader'] and result['publications_restored'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
