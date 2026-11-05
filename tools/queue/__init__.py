"""Persistent build jobs; compiler and guest decisions remain in existing stages."""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HOME = Path('/workspaces/store/queue')
GIB = 1024 ** 3


def database(home):
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(home/'jobs.sqlite', timeout=60)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            key TEXT PRIMARY KEY, spec TEXT NOT NULL, state TEXT NOT NULL,
            priority INTEGER NOT NULL, submitted REAL NOT NULL,
            pid INTEGER, process TEXT, attempts INTEGER NOT NULL DEFAULT 0,
            result TEXT);
        CREATE TABLE IF NOT EXISTS notices (
            job TEXT NOT NULL, lane TEXT NOT NULL, delivered INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(job, lane));
    """)
    return db


def process_identity(pid):
    try:
        data = Path('/proc', str(pid), 'stat').read_text().rsplit(')', 1)[1].split()
        if data[0] == 'Z':
            return None
        return Path('/proc/sys/kernel/random/boot_id').read_text().strip()+':'+data[19]
    except (FileNotFoundError, ProcessLookupError):
        return None


def event_watch(path):
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), 'inotify_init1')
    # Queue submissions and durable notices are atomic renames or closed writes.
    if libc.inotify_add_watch(fd, os.fsencode(path), 0x8 | 0x80 | 0x100) < 0:
        os.close(fd)
        raise OSError(ctypes.get_errno(), 'inotify_add_watch')
    return fd


def signal_queue(home):
    (Path(home)/'changed').touch()


def submit(spec, *, home=HOME, lane=None):
    """Deduplicate a frozen request; return immediately with its durable key."""
    encoded = json.dumps(spec, sort_keys=True)
    identity = hashlib.sha256(encoded.encode()).hexdigest()
    with database(home) as db:
        db.execute('BEGIN IMMEDIATE')
        active = db.execute("SELECT key FROM jobs WHERE spec=? AND state IN ('queued','running')",
                            (encoded,)).fetchone()
        if active:
            identity = active['key']
        else:
            if db.execute('SELECT key FROM jobs WHERE key=?', (identity,)).fetchone():
                identity += '-'+str(time.time_ns())
            db.execute("INSERT INTO jobs VALUES (?,?,'queued',?,?,NULL,NULL,0,NULL)",
                       (identity, encoded, spec['priority'], time.time()))
        if lane:
            db.execute('INSERT OR IGNORE INTO notices(job,lane) VALUES (?,?)',
                       (identity, str(Path(lane).resolve())))
    signal_queue(home)
    start(home)
    return identity


def submit_rung(args, *, root=ROOT, home=HOME):
    from tools.eval.whole_image.rebuild_snapshot import snapshot
    revision = subprocess.check_output(['git', 'rev-parse', args.commit],
                                       cwd=root, text=True).strip()
    patches = [Path(p).read_bytes() for p in args.patch]
    if args.kernel_source.resolve() != (root/'kernel').resolve():
        kernel = subprocess.check_output(['git', '-C', str(args.kernel_source),
                                          'rev-parse', 'HEAD'], text=True).strip()
        original = subprocess.check_output(['git', 'rev-parse', revision+':kernel'],
                                           cwd=root, text=True).strip()
        patches.append(('diff --git a/kernel b/kernel\nindex '+original+'..'+kernel+
                        ' 160000\n--- a/kernel\n+++ b/kernel\n@@ -1 +1 @@\n-Subproject commit '+
                        original+'\n+Subproject commit '+kernel+'\n').encode())
    kernel_patches = [Path(p).read_bytes() for p in args.kernel_patch]
    request = dict(commit=revision,
                   patches=[hashlib.sha256(p).hexdigest() for p in patches],
                   kernel_patches=[hashlib.sha256(p).hexdigest() for p in kernel_patches])
    source_key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    source, state = snapshot(root, revision, Path(home).parent/'snapshots'/source_key,
                             patches=patches, kernel_patches=kernel_patches)
    argv = ['--rung', args.rung, '--jobs', str(args.jobs), '--out', str(args.out.resolve()),
            '--kernel-source', str(source/'kernel')]
    for name in ('raw', 'work'):
        if getattr(args, name) is not None:
            argv += ['--'+name, str(getattr(args, name).resolve())]
    spec = dict(snapshot=str(source), python=sys.executable, source_state=str(source.parent/'source-state.json'),
                argv=argv, priority=10+int(args.rung.split('-', 1)[0]))
    identity = submit(spec, home=home, lane=args.lane)
    print(json.dumps(dict(job=identity, state='submitted', snapshot=str(source),
                          receipt=str(Path(home)/identity), lane=str(args.lane) if args.lane else None)))
    return 0


def start(home=HOME):
    """The kernel-held executor lock prevents duplicate dispatchers."""
    home = Path(home)
    with (home/'executor.log').open('ab') as log:
        subprocess.Popen([sys.executable, '-m', 'tools.queue', 'serve', '--home', str(home)],
                         cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         start_new_session=True)


def legacy_processes():
    """Count live old-path resource users without signalling or restarting them."""
    candidates = {}
    signatures = (b'compile-source', b'tools.aot.build', b'tools.eval measure',
                  b'qemu-system-', b'ld.lld', b'census_export.py')
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():
            continue
        try:
            argv = (path/'cmdline').read_bytes().replace(b'\0', b' ')
            if any(term in argv for term in signatures):
                stat = (path/'stat').read_text().rsplit(')', 1)[1].split()
                candidates[int(path.name)] = int(stat[1])
        except (FileNotFoundError, ProcessLookupError):
            continue
    # Only topmost matching processes consume a slot; descendants share it.
    return {pid: process_identity(pid) for pid in candidates
            if candidates[pid] not in candidates}


def resources_ready():
    memory = subprocess.check_output(['free', '-g'], text=True)
    available = int(memory.splitlines()[1].split()[-1])
    disk = os.statvfs('/workspaces')
    scratch = os.statvfs('/var/tmp')
    return (available >= 12 and disk.f_bavail*disk.f_frsize >= 20*GIB
            and scratch.f_bavail*scratch.f_frsize >= 15*GIB), memory


def notify(db, home):
    """An outbox remains pending until the lane acknowledges its durable notice."""
    for row in db.execute("SELECT key,result FROM jobs WHERE state='finished'").fetchall():
        directory = Path(home)/row['key']
        directory.mkdir(exist_ok=True)
        receipt = directory/'receipt.json'
        if not receipt.exists():
            temporary = receipt.with_suffix('.tmp')
            temporary.write_text(row['result']+'\n')
            temporary.replace(receipt)
    for row in db.execute("""SELECT notices.job, notices.lane, jobs.result
                            FROM notices JOIN jobs ON job=key
                            WHERE delivered=0 AND state='finished'""").fetchall():
        lane = Path(row['lane'])
        lane.mkdir(parents=True, exist_ok=True)
        notice = lane/('job-'+row['job']+'.json')
        if not notice.exists():
            temporary = notice.with_suffix('.tmp')
            temporary.write_text(row['result']+'\n')
            temporary.replace(notice)


def wait(job, lane, *, home=HOME):
    """Block in the kernel, then acknowledge; no periodic model/CLI polling."""
    lane = Path(lane)
    lane.mkdir(parents=True, exist_ok=True)
    fd = event_watch(lane)
    with database(home) as db:
        db.execute('INSERT OR IGNORE INTO notices(job,lane) VALUES (?,?)',
                   (job, str(lane.resolve())))
    signal_queue(home)
    start(home)
    try:
        while True:
            with database(home) as db:
                row = db.execute('SELECT result FROM jobs WHERE key=? AND state=\'finished\'',
                                 (job,)).fetchone()
                if row:
                    db.execute('UPDATE notices SET delivered=1 WHERE job=? AND lane=?',
                               (job, str(lane.resolve())))
                    return json.loads(row['result'])
            select.select([fd], [], [])
            os.read(fd, 65536)
    finally:
        os.close(fd)


def serve(home=HOME):
    home = Path(home)
    db = database(home)
    lock = (home/'executor.lock').open('a')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    fd = event_watch(home)
    children = {}
    try:
        while True:
            active = []
            for row in db.execute("SELECT * FROM jobs WHERE state='running'").fetchall():
                pid = row['pid']
                live = process_identity(pid)
                if live is not None and live == row['process']:
                    active.append(pid)
                    continue
                with db:
                    updated = db.execute(
                        "UPDATE jobs SET state='queued',pid=NULL,process=NULL "
                        "WHERE key=? AND state='running' AND pid=? AND process IS ?",
                        (row['key'], pid, row['process'])).rowcount
                if not updated:
                    continue  # A terminal receipt won the race.
                # A dead worker can leave descendants. Identify only this
                # request's children, never a subsequently reused process group.
                marker = ('EBPFOS_QUEUE_JOB='+row['key']).encode()
                for process in Path('/proc').iterdir():
                    if not process.name.isdigit():
                        continue
                    handle = None
                    try:
                        handle = os.pidfd_open(int(process.name))
                        if marker in (process/'environ').read_bytes().split(b'\0'):
                            signal.pidfd_send_signal(handle, signal.SIGKILL)
                    except (FileNotFoundError, ProcessLookupError):
                        pass
                    finally:
                        if handle is not None:
                            os.close(handle)
                child = children.pop(pid, None)
                if child:
                    child.wait()
            notify(db, home)
            legacy = legacy_processes()
            own_groups = set(active)
            # Ignore this executor and workers already counted in the table.
            for pid, stamp in list(legacy.items()):
                try:
                    own = os.getpgid(pid) in own_groups
                except ProcessLookupError:
                    own = True
                if pid == os.getpid() or pid in own_groups or own or stamp is None:
                    del legacy[pid]
            ready, memory = resources_ready()
            pending = db.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY priority,submitted LIMIT 1").fetchone()
            if pending and not active and not legacy and ready:
                directory = home/pending['key']
                directory.mkdir(exist_ok=True)
                (directory/'memory.txt').write_text(memory)
                with (directory/'worker.log').open('ab') as log:
                    child = subprocess.Popen([sys.executable, '-m', 'tools.queue', 'worker',
                                              pending['key'], '--home', str(home)],
                                             cwd=ROOT, stdout=log, stderr=log, stdin=subprocess.PIPE,
                                             start_new_session=True)
                children[child.pid] = child
                with db:
                    db.execute("UPDATE jobs SET state='running',pid=?,process=?,attempts=attempts+1 WHERE key=?",
                               (child.pid, process_identity(child.pid), pending['key']))
                child.stdin.write(b'1')
                child.stdin.close()
                active.append(child.pid)
            watched = []
            try:
                for pid in set(active) | set(legacy):
                    try:
                        watched.append(os.pidfd_open(pid))
                    except ProcessLookupError:
                        pass
                # Timeouts retry resource availability, never job completion or
                # lane wakeups. Process exits and submissions wake immediately.
                select.select([fd, *watched], [], [], 30 if pending else None)
                try:
                    os.read(fd, 65536)
                except BlockingIOError:
                    pass
            finally:
                for descriptor in watched:
                    os.close(descriptor)
    finally:
        os.close(fd)
        db.close()
        lock.close()


def worker(identity, home=HOME):
    """Run the existing recipe in its frozen tree; publish one terminal receipt."""
    home = Path(home)
    db = database(home)
    # A pipe hands the committed claim to the child without a startup race.
    if sys.stdin.buffer.read(1) != b'1':
        return
    row = db.execute('SELECT * FROM jobs WHERE key=?', (identity,)).fetchone()
    spec = json.loads(row['spec'])
    started = time.time()
    argv = list(spec['argv'])
    if '--rung' in argv:
        for name, suffix in [('work', 'work'), ('raw', 'raw')]:
            if '--'+name not in argv:
                argv += ['--'+name, str(home/identity/suffix)]
        argv += ['--queue-job', str(home/identity)]
    command = [spec.get('python', sys.executable), '-m', 'tools.eval', 'measure', *argv]
    try:
        env = dict(os.environ, EBPFOS_QUEUE_JOB=identity, PYTHONDONTWRITEBYTECODE='1')
        rc = subprocess.call(command, cwd=spec['snapshot'], env=env, stdin=subprocess.DEVNULL)
        receipt = dict(job=identity, command=command, snapshot=spec['snapshot'],
                       started=started, ended=time.time(), returncode=rc,
                       attempt=row['attempts'], source_state=spec.get('source_state'),
                       first_failure=str(home/identity/'worker.log') if rc else None)
        with db:
            db.execute("UPDATE jobs SET state='finished',result=? WHERE key=?",
                       (json.dumps(receipt), identity))
        signal_queue(home)
    finally:
        db.close()
