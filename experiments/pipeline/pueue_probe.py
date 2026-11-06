"""Observe real isolated Pueue restart, scheduling and completion callbacks."""
import argparse
import json
import os
from pathlib import Path
import select
import shlex
import signal
import subprocess
import sys
import time


def emit(root, event, **values):
    row = dict(event=event, time_ns=time.time_ns(), pid=os.getpid(), **values)
    data = (json.dumps(row)+'\n').encode()
    fd = os.open(root/'events.jsonl', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    with (root/'events.fifo').open('wb', buffering=0) as stream:
        stream.write(data)


def task(args):
    emit(args.root, 'task_start', label=args.label)
    if args.gate:
        with args.gate.open('rb', buffering=0) as stream:
            stream.read(1)
    emit(args.root, 'task_end', label=args.label)


def callback(args):
    emit(args.root, 'callback', task_id=args.task_id, result=args.result,
         exit_code=args.exit_code)


def probe(args):
    root, raw = args.root.resolve(), args.raw.resolve()
    root.mkdir(parents=True, exist_ok=False)
    raw.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).resolve()
    fifo = root/'events.fifo'
    os.mkfifo(fifo)
    events_fd = os.open(fifo, os.O_RDWR | os.O_NONBLOCK)
    events, pending = [], b''
    config = root/'pueue.json'
    cb = shlex.join([sys.executable, str(script), 'callback', '--root', str(root),
                    '--task-id', '{{ id }}', '--result', '{{ result }}',
                    '--exit-code', '{{ exit_code }}'])
    config.write_text(json.dumps(dict(shared=dict(pueue_directory=str(root/'data'),
        runtime_directory=str(root/'data'), unix_socket_path=str(root/'data/pueue.socket')),
        daemon=dict(callback=cb))))
    transcript = (raw/'commands.jsonl').open('a')
    daemon = None
    daemon_log = None
    all_pids = set()
    report = dict(started=time.time(), source=str(script), root=str(root))

    def run(*argv, timeout=30):
        actual = ['pueue', '-c', str(config), *map(str, argv)]
        result = subprocess.run(actual, capture_output=True, text=True, timeout=timeout)
        if argv[:2] == ('status', '--json') and result.returncode == 0:
            data = json.loads(result.stdout)
            for value in data.get('tasks', {}).values():
                value.pop('envs', None)
            result.stdout = json.dumps(data)
        transcript.write(json.dumps(dict(argv=actual, returncode=result.returncode,
                         stdout=result.stdout, stderr=result.stderr))+'\n')
        transcript.flush()
        result.check_returncode()
        return result.stdout

    def observe(name):
        data = json.loads(run('status', '--json'))
        (raw/(name+'.json')).write_text(json.dumps(data, indent=2)+'\n')
        return data

    def start_daemon(label):
        nonlocal daemon, daemon_log
        daemon_log = (raw/(label+'.log')).open('wb')
        daemon = subprocess.Popen(['pueued', '-c', str(config)],
                                  stdout=daemon_log, stderr=subprocess.STDOUT)
        # Local readiness, not a model polling loop or a job completion watcher.
        deadline = time.monotonic()+30
        while True:
            result = subprocess.run(['pueue', '-c', str(config), 'status', '--json'],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if result.returncode == 0:
                return
            if daemon.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError('isolated daemon did not become ready')
            time.sleep(0.05)

    def wait_event(predicate):
        nonlocal pending
        deadline = time.monotonic()+30
        while True:
            for row in events:
                if predicate(row):
                    return row
            ready, _, _ = select.select([events_fd], [], [], max(0, deadline-time.monotonic()))
            if not ready:
                raise TimeoutError('probe event did not arrive; inspect retained raw events')
            pending += os.read(events_fd, 65536)
            while b'\n' in pending:
                row, pending = pending.split(b'\n', 1)
                value = json.loads(row)
                events.append(value)
                if value['event'] == 'task_start':
                    all_pids.add(value['pid'])

    def add(label, priority=0, gate=None):
        command = [sys.executable, str(script), 'task', '--root', str(root), '--label', label]
        if gate:
            command += ['--gate', str(gate)]
        return run('add', '--group', 'heavy', '--priority', priority,
                   '--label', label, '--print-task-id', shlex.join(command)).strip()

    try:
        report['pueue_version'] = subprocess.check_output(['pueue', '--version'], text=True).strip()
        report['pueued_version'] = subprocess.check_output(['pueued', '--version'], text=True).strip()
        start_daemon('daemon-before')
        run('group', 'add', 'heavy')
        run('parallel', '--group', 'heavy', '1')
        gate = root/'release.fifo'
        os.mkfifo(gate)
        running_id = add('running-at-kill', gate=gate)
        started = wait_event(lambda row: row.get('label') == 'running-at-kill' and row['event'] == 'task_start')
        queued_id = add('queued-at-kill')
        report.update(running_id=running_id, queued_id=queued_id, old_task_pid=started['pid'])
        observe('before-kill')
        killed_pid = daemon.pid
        os.kill(killed_pid, signal.SIGKILL)
        report['daemon_kill_returncode'] = daemon.wait()
        daemon_log.close()
        report['old_task_alive_after_kill'] = Path('/proc/'+str(started['pid'])).exists()
        start_daemon('daemon-after')
        report['restored'] = observe('after-restart')
        report['old_task_alive_after_restart'] = Path('/proc/'+str(started['pid'])).exists()
        # Release only this probe's orphan/restarted reader(s), never any real job.
        try:
            fd = os.open(gate, os.O_WRONLY | os.O_NONBLOCK)
        except OSError:
            report['gate_has_reader_after_restart'] = False
        else:
            report['gate_has_reader_after_restart'] = True
            os.write(fd, b'\n'*64)
            os.close(fd)
        wait_event(lambda row: row['event'] == 'task_end' and row['pid'] == started['pid'])
        # Pueue 4.0.4 restores interrupted tasks as Killed and pauses the group.
        # Record native state first; explicit recovery below is separate evidence.
        run('restart', '--in-place', running_id)
        run('start', '--group', 'heavy')
        restarted = wait_event(lambda row: row['event'] == 'task_start' and
            row.get('label') == 'running-at-kill' and row['pid'] != started['pid'])
        with gate.open('wb', buffering=0) as stream:
            stream.write(b'\n')
        for task_id in (running_id, queued_id):
            wait_event(lambda row: row['event'] == 'callback' and row.get('task_id') == task_id)
        run('wait', '--group', 'heavy')
        report['explicitly_restarted_task_pid'] = restarted['pid']
        observe('restored-finished')
        # A new completion proves the callback process runs after daemon restart.
        post_id = add('post-restart')
        wait_event(lambda row: row['event'] == 'callback' and row.get('task_id') == post_id)
        run('wait', '--group', 'heavy')
        report['post_restart_callback_task_id'] = post_id
        run('pause', '--group', 'heavy', '--wait')
        ids = {label: add(label, priority) for label, priority in
               [('priority-low', 0), ('priority-high', 20), ('priority-middle', 10)]}
        observe('priority-queued')
        run('start', '--group', 'heavy')
        for task_id in ids.values():
            wait_event(lambda row: row['event'] == 'callback' and row.get('task_id') == task_id)
        run('wait', '--group', 'heavy')
        observe('final')
        report['priority_ids'] = ids
        report['priority_start_order'] = [row['label'] for row in events
            if row['event'] == 'task_start' and row.get('label', '').startswith('priority-')]
        report['completed'] = True
    except Exception as error:
        report['error'] = repr(error)
        raise
    finally:
        report['ended'] = time.time()
        (raw/'observations.json').write_text(json.dumps(report, indent=2)+'\n')
        if (root/'events.jsonl').exists():
            (raw/'events.jsonl').write_bytes((root/'events.jsonl').read_bytes())
        if daemon is not None and daemon.poll() is None:
            try:
                run('shutdown')
                daemon.wait(timeout=10)
            except Exception:
                daemon.terminate()
                daemon.wait(timeout=10)
        for pid in all_pids:
            try:
                command = Path('/proc/'+str(pid)+'/cmdline').read_bytes()
                if str(script).encode() in command and str(root).encode() in command:
                    os.kill(pid, signal.SIGTERM)
            except (ProcessLookupError, FileNotFoundError):
                pass
        if daemon_log:
            daemon_log.close()
        transcript.close()
        os.close(events_fd)
    print(json.dumps(dict(raw=str(raw), observations=report)), flush=True)



def limit_task(args):
    import mmap, resource
    limit = 20*1024**3
    assert resource.getrlimit(resource.RLIMIT_AS) == (limit, limit)
    with mmap.mmap(-1, 16*1024**3):
        pass
    try:
        mmap.mmap(-1, 21*1024**3)
    except OSError:
        pass
    else:
        raise AssertionError('allocation exceeded address-space limit')
    subprocess.run([sys.executable, '-c',
        'import resource; assert resource.getrlimit(resource.RLIMIT_AS)==('+str(limit)+','+str(limit)+')'],
        check=True)
    print('20 GiB soft/hard and child inheritance; 16 GiB mapping fits; 21 GiB refused')
    if (args.root/'release.fifo').exists():
        with (args.root/'started.fifo').open('w') as stream:
            stream.write(str(os.getpgrp()))
        with (args.root/'release.fifo').open('rb') as stream:
            stream.read(1)


def adapter(args):
    from tools.jobs import client, start, submit
    root, raw = args.root.resolve(), args.raw.resolve()
    root.mkdir(parents=True, exist_ok=False)
    raw.mkdir(parents=True, exist_ok=True)
    def launch():
        result = subprocess.run([sys.executable, '-m', 'tools.jobs', 'start',
            '--home', str(root)], capture_output=True, text=True)
        result.check_returncode()
        assert not result.stderr, result.stderr
    def receipt(request):
        deadline = time.monotonic()+10
        while not request.with_name('receipt.json').exists():
            assert time.monotonic() < deadline, 'completion callback missing'
            time.sleep(.05)
        return json.loads(request.with_name('receipt.json').read_text())
    try:
        launch()
        # Real CLI submission on the light group, without source export.
        result = subprocess.run([sys.executable, '-m', 'tools.jobs', 'submit',
            '--home', str(root), '--light', '--lane', 'REPRO',
            '--cwd', str(Path.cwd()), '--', sys.executable, '-m',
            'experiments.pipeline.pueue_probe', 'limit-task', '--root', str(root)],
            check=True, capture_output=True, text=True)
        first = json.loads(result.stdout)
        client(root, 'wait', first['job'])
        first_receipt = receipt(Path(first['receipt']).with_name('request.json'))
        assert first_receipt['returncode'] == 0
        # Reproduce daemon and worker loss, then let start recover the same ID.
        os.mkfifo(root/'started.fifo')
        os.mkfifo(root/'release.fifo')
        def started():
            with (root/'started.fifo').open() as stream:
                return int(stream.read())
        spec = dict(command=[sys.executable, '-m',
            'experiments.pipeline.pueue_probe', 'limit-task', '--root', str(root)],
            cwd=str(Path.cwd()), lane='REPRO', group='heavy', priority=1)
        identity, request = submit(spec, home=root, after=[first['job']])
        old_group = started()
        assert old_group != os.getpgrp()
        try:
            submit(spec, home=root)
        except RuntimeError as exc:
            assert 'key already queued' in str(exc)
        else:
            raise AssertionError('queued key was submitted twice')
        pid = int(subprocess.check_output(['pgrep', '-f',
            '^/usr/local/bin/pueued --config '+str(root/'pueue.yml')+'$'], text=True))
        os.kill(pid, signal.SIGKILL)
        os.killpg(old_group, signal.SIGKILL)
        launch()
        assert started() != old_group
        with (root/'release.fifo').open('wb') as stream:
            stream.write(b'x')
        client(root, 'wait', identity)
        second = receipt(request)
        assert second['returncode'] == 0
        (raw/'adapter.json').write_text(json.dumps(dict(first=first_receipt,
            after_daemon_kill=second), indent=2)+'\n')
        print('cold/stale-socket start without diagnostics; generic light/heavy, limits, dedupe, killed-worker recovery and callback: PASS')
    finally:
        client(root, 'shutdown')



def export_replay(args):
    import importlib.util, tempfile, tarfile, traceback
    command = json.loads(args.command.read_text())[3:]
    for option, value in [('--run', args.root/'run'), ('--output', args.root/'objects'),
                          ('--kernel-image', args.kernel_image)]:
        if value is not None:
            command[command.index(option)+1] = str(value)
    command = [arg for arg in command if arg != '--collect-only']
    if args.timeout_seconds is not None:
        command[command.index('--timeout-seconds')+1] = str(args.timeout_seconds)
    if args.memory_mib is not None:
        command[command.index('--memory-mib')+1] = str(args.memory_mib)
    args.root.mkdir(parents=True, exist_ok=True)
    if args.entries and not args.arm:
        from tools.aot.prepare import pool_labels
        first, last = map(int, args.entries.split(':'))
        files = json.loads(Path(command[command.index('--files')+1]).read_text())
        selected = args.root/'selected'
        selected.mkdir()
        lines = Path(files['image.tsv']).read_text().splitlines()[first:last]
        wanted = {'field-authority.tsv'} & files.keys()
        for line in lines:
            row = line.split('\t')
            wanted.update(name for name in (row[0],row[4]) if name != '-')
        (selected/'image.tsv').write_text('\n'.join(lines)+'\n')
        files = {name:files[name] for name in wanted}
        files['image.tsv'] = str((selected/'image.tsv').resolve())
        (selected/'files.json').write_text(json.dumps(files))
        command[command.index('--files')+1] = str((selected/'files.json').resolve())
        if '--constant-pools' in command:
            index = command.index('--constant-pools')+1
            pools = pool_labels(json.loads(Path(command[index]).read_text()), range(first,last))
            (selected/'pools.json').write_text(json.dumps(pools))
            command[index] = str((selected/'pools.json').resolve())
        args.command = selected/'command.json'
        args.command.write_text(json.dumps([sys.executable,'-m','tools.aot.export',*command]))
    if args.arm:
        if args.guest_source:
            spec = importlib.util.spec_from_file_location('tools.kvm_guest',
                args.guest_source/'__init__.py', submodule_search_locations=[str(args.guest_source)])
            module = importlib.util.module_from_spec(spec)
            sys.modules['tools.kvm_guest'] = module
            spec.loader.exec_module(module)
        from tools.aot import export
        if args.progress:
            original_guest = export.guest
            def progress_guest(work,out,image,files,launch,label,**options):
                lines = launch.splitlines()
                monitor = (
                    '(while :; do /bin/busybox sleep 10; echo REPRO_EXPORT_PROGRESS >/dev/console; '
                    '/bin/busybox grep -E '+shlex.quote('^[a-zA-Z0-9_.$-]+,(verified|trusted|native|pipeline_bug),')+
                    ' /output/objects/loads.csv | /bin/busybox tail -n 1 >/dev/console; '
                    '/bin/busybox ps >/dev/console 2>&1; '
                    'for comm in /proc/[0-9]*/comm; do '
                    'read -r name < "$comm"; [ "$name" = image_export ] || continue; '
                    'p=$(/bin/busybox dirname "$comm"); echo "$p" >/dev/console; '
                    'for info in stat syscall wchan stack; do echo "$info" >/dev/console; '
                    '/bin/busybox cat "$p/$info" >/dev/console 2>&1; done; done; '
                    '/bin/busybox tail -n 8 /output/export.stderr >/dev/console 2>&1; done) &\n'
                    'repro_watch=$!\n')
                traced = monitor+lines[0]+'\nrepro_rc=$?\nkill "$repro_watch"\n'+(
                    'echo "$repro_rc" > /output/export.rc\n')+'\n'.join(lines[2:])+'\n'
                def registers(process, serial):
                    from tools.kvm_guest.memory import QMP
                    pending = [process.pid]
                    while pending:
                        pid = pending.pop()
                        proc = Path('/proc')/str(pid)
                        try:
                            argv = [v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
                            pending.extend((proc/'task'/str(pid)/'children').read_text().split())
                            if not argv or Path(argv[0]).name != 'qemu-system-x86_64' or '-qmp' not in argv:
                                continue
                            socket = argv[argv.index('-qmp')+1].split(',',1)[0].removeprefix('unix:')
                            qmp = QMP(socket)
                            try:
                                sample = qmp.command('human-monitor-command',
                                    {'command-line':'info registers -a'})
                            finally:
                                qmp.close()
                            with (out/'registers.jsonl').open('a') as log:
                                log.write(json.dumps(dict(time=time.time(),registers=sample))+'\n')
                        except (FileNotFoundError, ProcessLookupError):
                            continue
                return original_guest(work,out,image,files,traced,label,on_serial=registers,**options)
            export.guest = progress_guest
        sys.argv = ['tools.aot.export', *command]
        export.main()
        return
    root = Path.cwd()
    revisions = [('before', subprocess.check_output(['git','rev-parse',args.revision], text=True).strip()),
                 ('current', subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip())]
    if args.only:
        revisions = [row for row in revisions if row[0] == args.only]
    rows = []
    with tempfile.TemporaryDirectory(prefix='repro-guest-replay-') as temporary:
        for arm, revision in revisions:
            destination = Path(temporary)/arm
            destination.mkdir()
            process = subprocess.Popen(['git','archive',revision,'tools/kvm_guest'], stdout=subprocess.PIPE)
            try:
                with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
                    archive.extractall(destination, filter='data')
            finally:
                process.stdout.close()
                if process.wait():
                    raise RuntimeError('guest source export failed')
            argv = [sys.executable,'-m','experiments.pipeline.pueue_probe','export-replay',
                '--arm','--root',str(args.root/arm),'--command',str(args.command.resolve()),
                '--guest-source',str(destination/'tools/kvm_guest')]
            if args.kernel_image:
                argv += ['--kernel-image', str(args.kernel_image.resolve())]
            if args.progress:
                argv += ['--progress']
            if args.timeout_seconds is not None:
                argv += ['--timeout-seconds', str(args.timeout_seconds)]
            if args.memory_mib is not None:
                argv += ['--memory-mib', str(args.memory_mib)]
            with (args.root/(arm+'.log')).open('w') as log:
                rc = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT).returncode
            rows.append(dict(arm=arm, guest_commit=revision, returncode=rc))
            (args.root/'comparison.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(rows))




def guest_socket(args):
    import tempfile, tarfile
    from tools.kvm_guest import guest
    args.root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='queue-'+'x'*100, dir='/var/tmp') as tmp:
        previous = os.environ.get('TMPDIR')
        os.environ['TMPDIR'] = tmp
        try:
            guest(Path(tmp)/'work', args.root, args.kernel_image, {},
                  'echo socket-ready > /output/result', 'socket',
                  memory_mib=512, cpus=1, timeout_seconds=60, require_tsc=False)
        finally:
            if previous is None: os.environ.pop('TMPDIR')
            else: os.environ['TMPDIR'] = previous
    with tarfile.open(args.root/'socket-output.tar.gz') as archive:
        assert archive.extractfile('./result').read().strip() == b'socket-ready'
    print('long TMPDIR: real guest boot and output archive PASS')


def snapshot_proof(args):
    from tools.eval.whole_image.rebuild_snapshot import snapshot, source_files, discard
    root = Path.cwd()
    args.root.mkdir(parents=True,exist_ok=True)
    captured, identities = [], {}
    try:
        for index, revision in enumerate((args.revision,args.other)):
            source, state = snapshot(root,revision,args.root/str(index))
            captured.append(source.parent)
            entries = [dict(path='',tree=state['repository']['tree']),*state['submodules']]
            for entry in entries:
                for name, identity in source_files(root/entry['path'],entry['tree']):
                    if not entry['path'] and Path(name).parts[0] in ('.build','results'):
                        continue
                    path = source/entry['path']/name
                    if path.is_file() and not path.is_symlink():
                        inode = (path.stat().st_dev,path.stat().st_ino)
                        assert identities.setdefault(identity,inode) == inode, str(path)
        (args.root/'proof.json').write_text(json.dumps(dict(
            revisions=[args.revision,args.other],unchanged_files_share_inodes=True,
            source_compile_commands=0))+'\n')
        print('full Linux snapshots: unchanged files share inodes; no Source compilation')
    finally:
        for path in captured:
            discard(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('probe', 'task', 'callback', 'adapter', 'limit-task', 'export-replay', 'snapshot-proof', 'guest-socket'):
        sub = modes.add_parser(mode)
        sub.add_argument('--root', type=Path, required=True)
        if mode in ('probe', 'adapter'):
            sub.add_argument('--raw', type=Path, required=True)
        elif mode == 'guest-socket':
            sub.add_argument('--kernel-image', type=Path, required=True)
        elif mode == 'snapshot-proof':
            sub.add_argument('--revision', default='HEAD')
            sub.add_argument('--other', default='50009c0545')
        elif mode == 'export-replay':
            sub.add_argument('--command', type=Path, required=True)
            sub.add_argument('--kernel-image', type=Path)
            sub.add_argument('--revision', default='a7dc517ece^')
            sub.add_argument('--guest-source', type=Path)
            sub.add_argument('--arm', action='store_true')
            sub.add_argument('--only', choices=['before','current'])
            sub.add_argument('--progress', action='store_true')
            sub.add_argument('--timeout-seconds', type=int)
            sub.add_argument('--memory-mib', type=int)
            sub.add_argument('--entries', help='diagnostic window FIRST:STOP in the stored plan')
        elif mode == 'task':
            sub.add_argument('--label', required=True)
            sub.add_argument('--gate', type=Path)
        elif mode == 'callback':
            sub.add_argument('--task-id', required=True)
            sub.add_argument('--result', required=True)
            sub.add_argument('--exit-code', required=True)
    args = parser.parse_args()
    globals()[args.mode.replace('-', '_')](args)


if __name__ == '__main__':
    main()
