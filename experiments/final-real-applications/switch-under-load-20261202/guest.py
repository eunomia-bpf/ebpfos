"""Guest application barrier and observations around the existing controller."""
import argparse
import ctypes as C
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('/output')


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def append(name, value):
    with (OUT / name).open('a') as stream:
        stream.write(json.dumps(value) + '\n')


def clock(event):
    begin = time.monotonic_ns()
    wall = time.time_ns()
    end = time.monotonic_ns()
    row = dict(event=event, monotonic_before_ns=begin, wall_ns=wall, monotonic_after_ns=end)
    append('clock.jsonl', row)
    return row


def memory(event, **fields):
    values = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        parts = value.split()
        if len(parts) == 2 and parts[1] == 'kB':
            values[key] = int(parts[0])
    append('memory.jsonl', dict(event=event, monotonic_ns=time.monotonic_ns(), meminfo_kib=values, **fields))


def until(deadline):
    while True:
        remaining = (deadline - time.monotonic_ns()) / 1e9
        if remaining <= 0:
            return
        time.sleep(remaining)


def load_controller():
    spec = importlib.util.spec_from_file_location('existing_controller', '/segment-control.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def control():
    controller = load_controller()
    cfg = json.loads(Path('/switchpause-config.json').read_text())

    def windows(args, result, marker, *, lib=None, link=-1, policies=(), functions=(), maps=(), retained=None):
        # entry_segments owns staging, retained FDs, policies, and detach.
        # This experiment supplies its absolute schedule and observations.
        (OUT / 'fair.ready').write_text('ready\n')
        while not (OUT / 'start.json').exists():
            time.sleep(.01)
        schedule = json.loads((OUT / 'start.json').read_text())
        start = schedule['start_ns']
        until(start)
        memory('loaded-before-first-publication', selection=0)
        current = 0
        result.update(transitions=[], functions=len(functions), operations=len(maps), component_loads=1,
                      first_switch_offset_seconds=5, switches=cfg['switches'], interval_seconds=cfg['switch_interval_seconds'])
        for index in range(1, cfg['switches'] + 1):
            selected = index % 2
            deadline = start + int((5 + (index - 1) * cfg['switch_interval_seconds']) * 1e9)
            until(deadline)
            clock('switch-' + str(index))
            memory('before-update', index=index, selection=current)
            controller.switch_marker(args, marker, 'update_begin', index, 'upstream' if selected else 'image')
            begin = time.monotonic_ns()
            rc = lib.rt_kernel_rule_update(link, policies[selected], policies[current])
            end = time.monotonic_ns()
            error = C.get_errno() if rc < 0 else 0
            controller.switch_marker(args, marker, 'update_end', index, 'upstream' if selected else 'image')
            row = dict(index=index, action='publication' if selected else 'restoration', selection=selected,
                       deadline_ns=deadline, begin_ns=begin, end_ns=end, duration_ns=end-begin,
                       start_lateness_ns=begin-deadline, returncode=rc, errno=error)
            result['transitions'].append(row)
            append('transitions.jsonl', row)
            if rc >= 0:
                current = selected
            memory('after-update', index=index, selection=current)
            if index in (1, 2, cfg['switches']):
                inventory('selection-' + str(index))
            args.result.write_text(json.dumps(result, indent=2) + '\n')
        until(schedule['end_ns'])
        memory('measured-end', selection=current)
        return result

    controller.segment_windows = windows
    sys.argv = ['/segment-control.py', *sys.argv[2:]]
    controller.main()


def inventory(event):
    for kind in ('prog', 'map', 'link'):
        p = subprocess.run(['/usr/local/bin/bpftool', '-j', kind, 'show'], text=True, capture_output=True)
        try:
            rows = json.loads(p.stdout)
        except json.JSONDecodeError:
            rows = None
        save('inventory-' + event + '-' + kind + '.json', dict(returncode=p.returncode, rows=rows, stderr=p.stderr))


def worker(name):
    cfg = json.loads(Path('/switchpause-config.json').read_text())
    (OUT / (name + '.ready')).write_text('ready\n')
    while not (OUT / 'start.json').exists():
        time.sleep(.01)
    schedule = json.loads((OUT / 'start.json').read_text())
    until(schedule['start_ns'] + (5_000_000_000 if name == 'm10' else 0))
    clock(name + '-start')
    seconds = str(cfg['measurement_seconds'])
    common = ['-h', '127.0.0.1', '-U', 'postgres', 'postgres']
    commands = {
        'database': ['pgbench', '--random-seed=42', '-n', '-M', 'prepared', '-c16', '-j4', '-T'+seconds,
                     '-r', '-l', '--log-prefix=/data/switchpause-pgbench', *common],
        'nginx': ['wrk', '--latency', '-t4', '-c32', '-d'+seconds+'s', 'http://127.0.0.1:8080/'],
        'redis-set': ['redis-benchmark', '-h', '127.0.0.1', '-p', '6379', '--threads', '4', '--seed', '42',
                      '-t', 'set', '-n', '2000000000', '-c', '32', '-P', '1', '-r', '100000', '-d', '256', '--csv'],
        'redis-get': ['redis-benchmark', '-h', '127.0.0.1', '-p', '6379', '--threads', '4', '--seed', '42',
                      '-t', 'get', '-n', '2000000000', '-c', '32', '-P', '1', '-r', '100000', '-d', '256', '--csv'],
        'm10': ['/usr/bin/python3.12', '/segment-control.py', '--library', '/libcomponent.so',
                '--a-plan', '/A/image.tsv', '--a-log', '/output/A.load.log',
                '--b-plan', '/B/image.tsv', '--b-log', '/output/B.load.log',
                '--cgroup', '/sys/fs/cgroup/nginx-wakeup', '--cycles', '2000', '--hold-ms', '20']}
    command = commands[name]
    env = os.environ.copy()
    env['SWITCHPAUSE_END_NS'] = str(schedule['end_ns'])
    compressor = None
    started = time.monotonic_ns()
    with (OUT / (name + '.txt')).open('wb') as stdout, (OUT / (name + '.stderr')).open('wb') as stderr:
        if name in ('nginx', 'redis-set', 'redis-get'):
            with (OUT / (name + '.requests.csv.gz')).open('wb') as compressed:
                compressor = subprocess.Popen(['/bin/busybox', 'gzip', '-1'], stdin=subprocess.PIPE, stdout=compressed)
                descriptor = compressor.stdin.fileno()
                env['SWITCHPAUSE_LOG_FD'] = str(descriptor)
                child = subprocess.Popen(command, stdout=stdout, stderr=stderr, env=env, pass_fds=(descriptor,))
                compressor.stdin.close()
                rc = child.wait()
                gzip_rc = compressor.wait()
        else:
            child = subprocess.Popen(command, stdout=stdout, stderr=stderr, env=env)
            rc = child.wait()
            gzip_rc = None
    ended = time.monotonic_ns()
    (OUT / (name + '.rc')).write_text(str(rc) + '\n')
    save(name + '-process.json', dict(command=command, spawn_begin_ns=started, completed_ns=ended,
                                   returncode=rc, gzip_returncode=gzip_rc))
    clock(name + '-end')
    return rc if rc else (gzip_rc or 0)


def stage(label):
    command = ['/usr/local/bin/image-link', '--result', '/output/'+label+'.tx.json', '--jit-metadata',
               '--cgroup', '/sys/fs/cgroup/stage-'+label, '/'+label+'/image.tsv', '--',
               '/bin/busybox', 'sh', '/hold.sh', '/output/'+label+'.ready', '/run/release-'+label]
    return subprocess.Popen(command, stdout=(OUT/(label+'.load.log')).open('wb'),
                            stderr=(OUT/(label+'.load.stderr')).open('wb'))


def wait_ready(path, owners):
    while not path.exists():
        dead = [(pid.pid, pid.returncode) for pid in owners if pid.poll() is not None]
        if dead:
            raise RuntimeError('owners exited before '+str(path)+': '+str(dead))
        time.sleep(.02)


def run(image):
    cfg = json.loads(Path('/switchpause-config.json').read_text())
    memory('applications-warm-before-component-load', image=image)
    clock('before-load')
    children = []
    owners = []
    fair = None
    inventory('before-load')
    if image == 'native-component':
        owners = [stage(label) for label in ('A', 'B')]
        for label in ('A', 'B'):
            wait_ready(OUT/(label+'.ready'), owners)
        memory('m10-loaded-before-fair-load', image=image)
        command = ['/usr/local/bin/image-link', '--result', '/output/fair.tx.json', '--jit-metadata',
                   '/switch/image.tsv', '--', '/usr/bin/python3.12', '/switchpause-guest.py', 'control',
                   '--entry-segments', '--library', '/libcomponent.so', '--bpftool', '/usr/local/bin/bpftool',
                   '--bootstrap-receipt', '/output/fair.tx.json', '--bootstrap-plan', '/switch/image.tsv',
                   '--switches', str(cfg['switches']), '--switch-markers', '--marker', '/output/markers.txt',
                   '--result', '/output/segment-controller.json', '--retain-stored-addresses',
                   '--retained-version', 'fair/v7.2-job3417-native', '--retention-result', '/output/retained-version.json']
        fair = subprocess.Popen(command, stdout=(OUT/'fair.load.log').open('wb'), stderr=(OUT/'fair.load.stderr').open('wb'))
        wait_ready(OUT/'fair.ready', [fair, *owners])
        inventory('loaded-before-selection')
    names = ['database', 'nginx', 'redis-set', 'redis-get']
    if image == 'native-component':
        # The unchanged reader uses explicit task scopes, inherited at fork.
        trace = Path('/sys/kernel/tracing/trace_marker')
        for tid in Path('/sys/fs/cgroup/nginx-wakeup/cgroup.threads').read_text().split():
            trace.write_text('M10V1 event=scope pid='+tid+' scope=selected\n')
        names.append('m10')
    for name in names:
        children.append(subprocess.Popen(['/usr/bin/python3.12', '/switchpause-guest.py', 'worker', name]))
    for name in names:
        wait_ready(OUT/(name+'.ready'), children)
    start = time.monotonic_ns() + 2_000_000_000
    schedule = dict(start_ns=start, end_ns=start+cfg['measurement_seconds']*1_000_000_000,
                    image=image, client_names=names)
    save('start.pending.json', schedule)
    os.rename(OUT/'start.pending.json', OUT/'start.json')
    until(start)
    clock('measured-start')
    memory('measured-start', image=image)
    if image == 'native':
        for index in range(1, cfg['switches'] + 1):
            until(start + int((5 + (index-1)*cfg['switch_interval_seconds'])*1e9))
            clock('native-boundary-'+str(index))
            memory('native-boundary', index=index, image=image)
    else:
        fair_rc = fair.wait()
        (OUT/'fair.rc').write_text(str(fair_rc)+'\n')
    for name, child in zip(names, children):
        child.wait()
    clock('measured-end')
    memory('applications-completed', image=image)
    if image == 'native-component':
        for label in ('A', 'B'):
            descriptor = os.open('/run/release-'+label, os.O_WRONLY | os.O_NONBLOCK)
            os.write(descriptor, b'release\n')
            os.close(descriptor)
        for label, child in zip(('A', 'B'), owners):
            (OUT/(label+'.rc')).write_text(str(child.wait())+'\n')
        inventory('after-restoration')
    for source in Path('/data').glob('switchpause-pgbench.*'):
        with source.open('rb') as incoming, (OUT/(source.name+'.gz')).open('wb') as target:
            subprocess.run(['/bin/busybox', 'gzip', '-1'], stdin=incoming, stdout=target, check=True)
    save('driver.json', dict(image=image, children={name:child.returncode for name,child in zip(names,children)},
                             fair_returncode=None if fair is None else fair.returncode, schedule=schedule))
    return int(any(child.returncode for child in children) or (fair is not None and fair.returncode != 0) or any(owner.returncode for owner in owners))


if __name__ == '__main__':
    if sys.argv[1] == 'control':
        control()
    elif sys.argv[1] == 'worker':
        sys.exit(worker(sys.argv[2]))
    else:
        try:
            sys.exit(run(sys.argv[2]))
        except Exception as error:
            save('driver-error.json', dict(type=type(error).__name__, message=str(error)))
            raise
