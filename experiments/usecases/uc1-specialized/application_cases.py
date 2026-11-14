"""Real Q2/Q3 application baseline and storage preflight; this publishes no policy.

Reuse CORE's static base and the existing guest runner. Native/compiled here
names the boot image, not a claimed scope or policy. Live versions are integrated
only after their component and existing publication API are established.
"""
import argparse
import csv
import difflib
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import SETUP, require_static_binary
from experiments.perf.attribution.run import record_inputs
from tools.kvm_guest import guest


def properties(records, operations, database):
    return '\n'.join((
        'recordcount='+str(records), 'operationcount='+str(operations),
        'threadcount=4', 'fieldcount=10', 'fieldlength=100',
        'readproportion=1', 'updateproportion=0', 'insertproportion=0',
        'scanproportion=0', 'requestdistribution=zipfian',
        'insertorder=hashed', 'zeropadding=20', 'measurementtype=hdrhistogram',
        'status.interval=1', 'leveldb.dbname=/data/'+database,
        'leveldb.cache_size=67108864', 'leveldb.compression=no', ''))


def launch(case, duration, observe_files=False, read_ahead_kb=None):
    text = SETUP
    if read_ahead_kb is not None:
        text += f'echo {read_ahead_kb} > /sys/block/vda/queue/read_ahead_kb\n'
    text += '/bin/busybox cat /sys/block/vda/queue/read_ahead_kb > /output/read-ahead-kb\n'
    text += '''
bb=/bin/busybox
$bb ifconfig lo 127.0.0.1 up
$bb mkdir -p /data /sys/fs/cgroup
$bb mount -t ext4 /dev/vda /data
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/database /sys/fs/cgroup/peer /sys/fs/cgroup/redis
/usr/local/bin/ycsb -load -db leveldb -P /database.properties -s > /output/database-load.txt 2>&1
/usr/local/bin/leveldb-integrity /data/database > /output/database-before-integrity.txt 2>&1
'''
    if case == 'q2':
        text += '''
$bb mkdir -p /tmp/redis
$bb sh -c 'echo $$ > /sys/fs/cgroup/redis/cgroup.procs; exec /usr/local/bin/redis-server --bind 127.0.0.1 --port 6379 --save "" --appendonly no --daemonize yes --pidfile /tmp/redis/pid --dir /tmp/redis'
for attempt in $($bb seq 1 100); do
 if /usr/local/bin/redis-cli ping > /output/redis.ready 2>/output/redis-ready.stderr; then break; fi
 $bb sleep 0.05
done
$bb grep -qx PONG /output/redis.ready
/usr/local/bin/memtier_benchmark --server=127.0.0.1 --threads=4 --clients=1 --requests=10000 --ratio=1:0 --key-minimum=1 --key-maximum=10000 --key-pattern=S:S --data-size=256 --hide-histogram > /output/redis-warm.txt 2>&1
'''
    else:
        text += '''
/usr/local/bin/ycsb -load -db leveldb -P /peer.properties -s > /output/peer-load.txt 2>&1
/usr/local/bin/leveldb-integrity /data/peer > /output/peer-before-integrity.txt 2>&1
'''
    if observe_files:
        text += '''
$bb mkdir -p /trace
$bb mount -t tracefs tracefs /trace
echo 0 > /trace/tracing_on
echo 4096 > /trace/buffer_size_kb
device=$($bb cat /sys/class/block/vda/dev)
major=${device%:*}
minor=${device#*:}
dev=$((major * 1048576 + minor))
echo "s_dev == $dev" > /trace/events/filemap/mm_filemap_fault/filter
echo "s_dev == $dev" > /trace/events/readahead/page_cache_ra_unbounded/filter
echo 1 > /trace/events/filemap/mm_filemap_fault/enable
echo 1 > /trace/events/readahead/page_cache_ra_unbounded/enable
$bb find /data -type f -exec /bin/busybox stat -c '%d %i %s %n' '{}' ';' > /output/data-files.txt
echo 1 > /trace/tracing_on
'''
    text += '''
$bb sync
echo 3 > /proc/sys/vm/drop_caches
$bb cat /proc/diskstats > /output/diskstats-before
$bb cat /proc/vmstat > /output/vmstat-before
$bb cat /proc/uptime > /output/start.uptime
$bb sh -c 'echo $$ > /sys/fs/cgroup/database/cgroup.procs; /bin/busybox cat /proc/uptime > /output/database-start.uptime; /usr/local/bin/ycsb -run -db leveldb -P /database.properties -s & worker=$!; echo "$worker" > /output/database.pid; wait "$worker"; status=$?; /bin/busybox cat /proc/uptime > /output/database-end.uptime; exit "$status"' > /output/database.txt 2>&1 &
database=$!
echo "$database" > /output/database-controller.pid
'''
    if case == 'q2':
        text += f'''
$bb sh -c '/bin/busybox cat /proc/uptime > /output/peer-start.uptime; /usr/local/bin/memtier_benchmark --server=127.0.0.1 --threads=4 --clients=8 --test-time={duration} --ratio=1:9 --key-minimum=1 --key-maximum=10000 --key-pattern=R:R --data-size=256 --json-out-file=/output/redis.json --hide-histogram & worker=$!; echo "$worker" > /output/client.pid; wait "$worker"; status=$?; /bin/busybox cat /proc/uptime > /output/peer-end.uptime; exit "$status"' > /output/redis.txt 2>&1 &
peer=$!
'''
    else:
        text += '''
$bb sh -c 'echo $$ > /sys/fs/cgroup/peer/cgroup.procs; /bin/busybox cat /proc/uptime > /output/peer-start.uptime; /usr/local/bin/ycsb -run -db leveldb -P /peer.properties -s & worker=$!; echo "$worker" > /output/client.pid; wait "$worker"; status=$?; /bin/busybox cat /proc/uptime > /output/peer-end.uptime; exit "$status"' > /output/peer.txt 2>&1 &
peer=$!
'''
    text += '''
echo "$peer" > /output/peer-controller.pid
wait "$database"
wait "$peer"
$bb cat /proc/uptime > /output/end.uptime
$bb cat /proc/diskstats > /output/diskstats-after
$bb cat /proc/vmstat > /output/vmstat-after
'''
    if observe_files:
        text += '''
echo 0 > /trace/tracing_on
$bb cat /trace/trace > /output/filemap-trace.txt
for stats in /trace/per_cpu/cpu*/stats; do
 echo "$stats" >> /output/filemap-trace-stats.txt
 $bb cat "$stats" >> /output/filemap-trace-stats.txt
done
'''
    text += '/usr/local/bin/leveldb-integrity /data/database > /output/database-after-integrity.txt 2>&1\n'
    if case == 'q2':
        text += '/usr/local/bin/redis-cli shutdown nosave\n'
    else:
        text += '/usr/local/bin/leveldb-integrity /data/peer > /output/peer-after-integrity.txt 2>&1\n'
    return text + '$bb dmesg > /output/dmesg\necho complete > /output/complete\n'


def read(raw, name):
    return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()


def successful_operations(text, operation, expected):
    counts = re.findall(r'\['+operation+r':\s*Count=(\d+)', text)
    failures = re.findall(r'\[[A-Z]+-FAILED:\s*Count=(\d+)', text)
    if not counts or int(counts[-1]) != expected or any(int(n) for n in failures):
        raise ValueError('YCSB successful '+operation+' count differs from requested operations, or errors occurred')


def database_metrics(text, expected):
    successful_operations(text, 'READ', expected)
    completed = int(re.search(r'Run operations\(ops\):\s+(\d+)', text)[1])
    if completed != expected:
        raise ValueError(f'YCSB completed {completed} of {expected} operations')
    rate = float(re.search(r'Run throughput\(ops/sec\):\s+([\d.eE+-]+)', text)[1])
    groups = re.findall(r'\[READ:[^\]]*\b99=([\d.eE+-]+)', text)
    return [('throughput', rate, 'ops/s'), ('read_p99', float(groups[-1]), 'us'),
            ('read_errors', 0, 'operations')]


def overlap_metrics(raw, peer_name):
    intervals = {}
    for app in ('database', 'peer'):
        start, end = (float(read(raw, app+'-'+edge+'.uptime').split()[0])
                      for edge in ('start', 'end'))
        intervals[app] = (start, end)
    overlap = max(0, min(end for start, end in intervals.values())
                  - max(start for start, end in intervals.values()))
    rows = [('both', 'process_overlap', overlap, 's')]
    for app, (start, end) in intervals.items():
        label = 'database' if app == 'database' else peer_name
        elapsed = end-start
        rows += [(label, 'process_elapsed', elapsed, 's'),
                 (label, 'overlap_fraction', overlap/elapsed if elapsed else 0, 'fraction')]
    return rows


def prepare_policy(tree, run):
    """Compile a policy candidate and its original using the shared proposal path."""
    from tools.aot.outputs import write_if_changed
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare as package
    work = tree/'inputs/usecases/application-readaround'
    raw = tree/'raw/usecase-applications'/run
    work.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    original = (ROOT/'kernel/mm/filemap.c').read_text()
    changed = original.replace(
        'ra->start = max_t(long, 0, vmf->pgoff - ra->ra_pages / 2);',
        'ra->start = max_t(long, 0, vmf->pgoff - 2);').replace(
        'ra->size = ra->ra_pages;', 'ra->size = 4;').replace(
        'ra->async_size = ra->ra_pages / 4;', 'ra->async_size = 1;')
    source = work/'filemap-policy.c'
    write_if_changed(source, changed)
    write_if_changed(raw/'policy.diff', ''.join(difflib.unified_diff(
        original.splitlines(keepends=True), changed.splitlines(keepends=True),
        fromfile='kernel/mm/filemap.c', tofile='filemap-policy.c')))
    record_inputs(tree, raw, 4, extra=[Path(__file__), source])
    entries = compile_proposal(tree, Path('mm/.filemap.o.cmd'),
        ['filemap_fault'], work, source=source, original=True, direct_call_closure=True)
    package(entries, work/'package')
    control = json.loads((work/'original/prepared/entries.json').read_text())
    package(control, work/'original/package')
    print('Prepared mmap readaround candidate and original control; publication pending.')
    print('candidate entries:', len(entries), 'control entries:', len(control))


def witness_policy(tree, applications, run, image):
    """Exercise the candidate's load lifecycle with the existing SQLite binary."""
    import os
    raw = tree/'raw/usecase-applications'/run
    raw.mkdir(parents=True, exist_ok=True)
    loader = tree/'toolchain/llvm-bpf/bin/image-link'
    with (raw/'loader-build.log').open('w') as log:
        subprocess.run(['cmake', '--build', str(loader.parents[1]), '--target',
                        'image-link', '-j'+os.environ.get('JOBS', '24')],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    sqlite = applications/'sqlite3'
    for binary in (loader, sqlite):
        require_static_binary(binary)
    init = raw/'init.sql'
    init.write_text('''PRAGMA journal_mode=OFF;
PRAGMA synchronous=OFF;
CREATE TABLE records(id INTEGER PRIMARY KEY, value BLOB);
WITH RECURSIVE seq(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM seq WHERE x<32768)
INSERT INTO records SELECT x,zeroblob(1024) FROM seq;
PRAGMA integrity_check;
''')
    query = raw/'read.sql'
    query.write_text('''PRAGMA mmap_size=67108864;
SELECT count(*),sum(id),sum(length(value)),sum(value != zeroblob(1024)) FROM records;
.shell /bin/busybox cat /proc/$PPID/maps > /output/sqlite-maps-$PPID.txt
PRAGMA integrity_check;
''')
    clients = raw/'read-all.sh'
    clients.write_text('''pids=""
for n in 1 2 3 4; do
 /sqlite3 /data/application.db < /read.sql > "/output/sqlite-$n.txt" 2>&1 &
 pids="$pids $!"
done
status=0
for pid in $pids; do wait "$pid" || status=$?; done
exit "$status"
''')
    work = tree/'inputs/usecases/application-readaround'

    def attempt(arm):
        out = raw/arm
        out.mkdir(parents=True, exist_ok=True)
        package = work/('original/package' if arm == 'original' else 'package')
        files = {'image-link': loader, 'sqlite3': sqlite,
                 'init.sql': init, 'read.sql': query, 'read-all.sh': clients}
        files.update({'candidate/'+p.name: p.resolve() for p in package.iterdir() if p.is_file()})
        script = SETUP + '''
/bin/busybox mkdir -p /data /sys/fs/cgroup
/bin/busybox mount -t ext4 /dev/vda /data
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/selected
/sqlite3 /data/application.db < /init.sql > /output/sqlite-init.txt 2>&1
/bin/busybox sync
echo 3 > /proc/sys/vm/drop_caches
set +e
/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/selected /candidate/image.tsv -- /bin/busybox sh /read-all.sh > /output/loader.stdout 2> /output/loader.stderr
status=$?
echo "$status" > /output/publication.rc
set -e
/sqlite3 /data/application.db 'PRAGMA integrity_check;' > /output/sqlite-after.txt 2>&1
/bin/busybox dmesg > /output/dmesg
exit "$status"
'''
        (out/'launch.sh').write_text(script)
        subprocess.run(['sh', '-n', out/'launch.sh'], check=True)
        record_inputs(tree, out, 4, extra=[Path(__file__), out/'launch.sh', *files.values()])
        disk = out/'application.ext4'
        with disk.open('xb') as stream:
            stream.truncate(1024**3)
        subprocess.run(['mkfs.ext4', '-q', '-F', disk], check=True)
        guest(out/'staging', out, tree/'inputs'/(image+'.bzImage'), files, script,
              'guest', memory_mib=2048, cpus=4, timeout_seconds=300,
              extra_qemu_args=('-drive', 'if=virtio,format=raw,cache=none,file='+str(disk)),
              retire_staging=True)
        output = out/'guest'
        receipt = json.loads(read(output, 'publication.json'))
        checks = 0
        for n in range(1, 5):
            path = output/('sqlite-'+str(n)+'.txt.gz')
            if path.exists() and read(output, 'sqlite-'+str(n)+'.txt').splitlines() == [
                    '67108864', '32768|536887296|33554432|0', 'ok']:
                checks += 1
        mappings = sum('/data/application.db' in read(output, p.name[:-3])
                       for p in output.glob('sqlite-maps-*.txt.gz'))
        restored_integrity = read(output, 'sqlite-after.txt').strip() == 'ok'
        return (arm, image, int(read(output, 'launch.rc')), receipt['linked_entries'],
                receipt['restored_entries'], receipt['loaded_programs']['verified'],
                receipt['loaded_programs']['trusted'], checks, int(restored_integrity), mappings, str(output))

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(attempt, ('original', 'candidate')))
    with (raw/'load-lifecycle.csv').open('w') as stream:
        writer = csv.writer(stream)
        writer.writerow(('version', 'image', 'returncode', 'linked_entries', 'restored_entries',
                         'verified_loaded', 'trusted_loaded', 'sqlite_checks', 'after_integrity', 'mapped_clients', 'raw'))
        writer.writerows(rows)
    print((raw/'load-lifecycle.csv').read_text())
    print('Cgroup load lifecycle and SQLite mmap smoke only; per-file live update remains pending.')
    if any(r[2] or r[3] != 1 or r[4] != 1 or r[7] != 4 or r[8] != 1 or r[9] != 4 for r in rows):
        raise RuntimeError('Policy load lifecycle or SQLite data checks failed; raw output retained.')

def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--applications', type=Path, default=Path('/workspaces/store/apps/static'))
    p.add_argument('--case', choices=('q2', 'q3'), default='q3')
    p.add_argument('--image', choices=('native', 'aot'), default='native')
    p.add_argument('--run', required=True)
    p.add_argument('--observe-files', action='store_true',
                   help='untimed diagnostic: capture existing filemap/readahead tracepoints')
    p.add_argument('--records', type=int, default=2000000)
    p.add_argument('--operations', type=int, default=2000000)
    p.add_argument('--duration', type=int, default=60)
    p.add_argument('--read-ahead-kb', type=int,
                   help='existing device readahead control, applied before files open')
    p.add_argument('action', nargs='?', choices=('prepare', 'measure', 'witness'), default='measure')
    a = p.parse_args()
    if a.action == 'prepare':
        prepare_policy(a.tree, a.run)
        return
    if a.action == 'witness':
        witness_policy(a.tree, a.applications, a.run, a.image)
        return
    names = ['ycsb', 'leveldb-integrity']
    if a.case == 'q2': names += ['redis-server', 'redis-cli', 'memtier_benchmark']
    binaries = {name: a.applications/name for name in names}
    with ThreadPoolExecutor() as pool:
        list(pool.map(require_static_binary, binaries.values()))
    out = a.tree/'raw/usecase-applications'/a.run
    out.mkdir(parents=True, exist_ok=True)
    files = {'usr/local/bin/'+name: path for name, path in binaries.items()}
    for name, records in (('database', a.records), ('peer', min(a.records,10000))):
        path = out/(name+'.properties')
        path.write_text(properties(records, a.operations, name))
        files[path.name] = path
    script = launch(a.case, a.duration, a.observe_files, a.read_ahead_kb)
    (out/'launch.sh').write_text(script)
    subprocess.run(['sh','-n',out/'launch.sh'], check=True)
    record_inputs(a.tree, out, 4, extra=[Path(__file__),out/'launch.sh',*files.values()])
    disk = out/'database.ext4'
    with disk.open('xb') as stream: stream.truncate(8*1024**3)
    subprocess.run(['mkfs.ext4','-q','-F',disk], check=True)
    guest(out/'staging', out, a.tree/'inputs'/(a.image+'.bzImage'), files,
          script, 'guest', memory_mib=2048, cpus=4, timeout_seconds=3600,
          extra_qemu_args=('-drive','if=virtio,format=raw,cache=none,file='+str(disk)),
          retire_staging=True)
    raw = out/'guest'
    if read(raw,'complete').strip() != 'complete': raise ValueError('incomplete guest')
    successful_operations(read(raw,'database-load.txt'), 'INSERT', a.records)
    if a.case == 'q3':
        successful_operations(read(raw,'peer-load.txt'), 'INSERT', min(a.records,10000))
    metrics = [('database',*row) for row in database_metrics(read(raw,'database.txt'),a.operations)]
    if a.case == 'q3':
        metrics += [('peer',*row) for row in database_metrics(read(raw,'peer.txt'),a.operations)]
    else:
        totals = json.loads(read(raw,'redis.json'))['ALL STATS']['Totals']
        errors = int(totals['Errors']) + int(totals['Connection Errors'])
        if errors: raise ValueError('memtier reported errors: '+str(errors))
        p99 = next(value for key,value in totals['Percentile Latencies'].items()
                   if key.startswith('p') and float(key[1:]) == 99)
        metrics += [('redis','throughput',float(totals['Ops/sec']),'ops/s'),
                    ('redis','p99',float(p99),'ms')]
    metrics += overlap_metrics(raw, 'redis' if a.case == 'q2' else 'peer')
    report = out/('diagnostic.csv' if a.observe_files else 'baseline.csv')
    with report.open('w') as stream:
        w=csv.writer(stream);w.writerow(('case','image','application','metric','value','unit'))
        w.writerows((a.case,a.image,*row) for row in metrics)
    print('Application baseline completed; no policy publication or scoped gain claimed.')
    if a.observe_files: print('File tracing enabled: diagnostic rates include observer overhead.')
    print(report.read_text())


if __name__ == '__main__': main()
