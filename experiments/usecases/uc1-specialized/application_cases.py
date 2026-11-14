"""Real Q2/Q3 application baseline and storage preflight; this publishes no policy.

Reuse CORE's static base and the existing guest runner. Native/compiled here
names the boot image, not a claimed scope or policy. Live versions are integrated
only after their component and existing publication API are established.
"""
import argparse
import csv
import difflib
import gzip
import io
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


DATABASE_WORKER = '''/bin/busybox cat /proc/uptime > /output/database-start.uptime
/usr/local/bin/ycsb -run -db leveldb -P /database.properties -s &
worker=$!
echo "$worker" > /output/database.pid
wait "$worker"
status=$?
/bin/busybox cat /proc/uptime > /output/database-end.uptime
exit "$status"
'''


def launch(case, duration, observe_files=False, read_ahead_kb=None, policy=None):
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
/usr/local/bin/memtier_benchmark --server=127.0.0.1 --threads=4 --clients=1 --requests=10000 --ratio=1:0 --key-minimum=1 --key-maximum=10000 --key-pattern=S:S --data-size=256 --failed-keys-file=/output/redis-warm-failed.csv --hide-histogram > /output/redis-warm.txt 2>&1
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
@DATABASE_COMMAND@ > /output/database.txt 2>&1 &
database=$!
echo "$database" > /output/database-controller.pid
'''
    if case == 'q2':
        text += f'''
$bb sh -c '/bin/busybox cat /proc/uptime > /output/peer-start.uptime; /usr/local/bin/memtier_benchmark --server=127.0.0.1 --threads=4 --clients=8 --test-time={duration} --ratio=1:9 --key-minimum=1 --key-maximum=10000 --key-pattern=R:R --data-size=256 --json-out-file=/output/redis.json --failed-keys-file=/output/redis-failed.csv --hide-histogram & worker=$!; echo "$worker" > /output/client.pid; wait "$worker"; status=$?; /bin/busybox cat /proc/uptime > /output/peer-end.uptime; exit "$status"' > /output/redis.txt 2>&1 &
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
    command = ("$bb sh -c 'echo $$ > /sys/fs/cgroup/database/cgroup.procs; exec /bin/busybox sh /database-worker.sh'"
               if policy is None else
               "/usr/local/bin/image-link --result /output/publication.json --jit-metadata "
               "--cgroup /sys/fs/cgroup/database /candidate/image.tsv -- /bin/busybox sh /database-worker.sh")
    return text.replace('@DATABASE_COMMAND@', command) + '$bb dmesg > /output/dmesg\necho complete > /output/complete\n'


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
    groups = re.findall(r'\[READ:[^\]]*?\s99=([\d.eE+-]+)', text)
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


def prepare_policy(tree, run, image):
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
    bind_policy_target(tree, image, raw)
    print('Prepared mmap readaround candidate and original control; publication pending.')
    print('candidate entries:', len(entries), 'control entries:', len(control))



def bind_policy_target(tree, image, raw):
    if image == 'native':
        return
    from tools.toolchain import path as tool_path
    from tools.aot.bind_koperations import relocate
    from tools.aot.frames import frames
    from runtime.link.image import prepare as package
    work = tree/'inputs/usecases/application-readaround'
    table = subprocess.check_output([tool_path('koperation-ids'),
            tree/'inputs/native.btf', tree/'inputs/aot.vmlinux'])
    (raw/'koperation-bindings.csv').write_bytes(table)
    bindings = {int(r['old_id']): {k:int(v) for k,v in r.items()}
                for r in csv.DictReader(io.StringIO(table.decode()))}
    def arm(name):
        source = work/'original' if name == 'original' else work
        target = work/('aot-'+name)
        target.mkdir(parents=True, exist_ok=True)
        entries = json.loads((source/'prepared/entries.json').read_text())
        result = []
        for index, entry in enumerate(entries):
            obj = target/('program-'+str(index)+'.o')
            relocate(entry['object'], obj, bindings, codegen=tree/'compiler/bpf-codegen',
                     source_invariants=name == 'original',
                     codegen_options=(() if name == 'original' else (
                         '--source-invariants-from='+str(work/'original/option-b-facts.json'),)))
            result.append(dict(entry, object=str(obj)))
        package(result, target/'package', frame_reader=frames)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(arm, ('original','candidate')))


def current_loader(raw):
    from contextlib import redirect_stderr
    from tools.toolchain import path as tool_path
    raw.mkdir(parents=True, exist_ok=True)
    with (raw/'loader-build.log').open('w') as log, redirect_stderr(log):
        return tool_path('image-link')


def redis_metrics(raw):
    data = json.loads(read(raw, 'redis.json'))
    if 'FATAL_ERROR' in data:
        raise ValueError('memtier fatal error: '+data['FATAL_ERROR'])
    totals = data['ALL STATS']['Totals']
    # Default SET/GET JSON omits Errors; use memtier's own terminal-failure CSV.
    failed = sum(1 for _ in csv.DictReader(io.StringIO(read(raw, 'redis-failed.csv'))))
    warm_failed = sum(1 for _ in csv.DictReader(io.StringIO(read(raw, 'redis-warm-failed.csv'))))
    connections = int(totals['Connection Errors'])
    if failed or connections or warm_failed:
        raise ValueError('memtier reports failed requests or connection errors')
    p99 = next(value for key,value in totals['Percentile Latencies'].items()
               if key.startswith('p') and float(key[1:]) == 99)
    return [('throughput',float(totals['Ops/sec']),'ops/s'),
            ('p99',float(p99),'ms'),('completed_operations',int(totals['Count']),'operations'),
            ('connection_errors',connections,'events'),('failed_requests',failed,'operations')]


def measure_application(a, loader=None):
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
    worker = out/'database-worker.sh'
    worker.write_text(DATABASE_WORKER)
    files[worker.name] = worker
    if a.policy:
        loader = loader or current_loader(out)
        require_static_binary(loader)
        files['usr/local/bin/image-link'] = loader
        work = a.tree/'inputs/usecases/application-readaround'
        package = (work/('aot-'+a.policy)/'package' if a.image == 'aot' else
                   work/('original/package' if a.policy == 'original' else 'package'))
        files.update({'candidate/'+p.name: p.resolve() for p in package.iterdir() if p.is_file()})
    script = launch(a.case, a.duration, a.observe_files, a.read_ahead_kb, a.policy)
    (out/'launch.sh').write_text(script)
    subprocess.run(['sh','-n',out/'launch.sh'], check=True)
    record_inputs(a.tree, out, 4, extra=[Path(__file__),out/'launch.sh',*files.values()])
    disk = out/'database.ext4'
    with disk.open('xb') as stream: stream.truncate(8*1024**3)
    subprocess.run(['mkfs.ext4','-q','-F',disk], check=True)
    guest(out/'staging', out, a.tree/'inputs'/(a.image+'.bzImage'), files,
          script, 'guest', memory_mib=2048, cpus=4, timeout_seconds=3600,
          extra_qemu_args=('-cpu',a.cpu,
                           '-drive','if=virtio,format=raw,cache=none,file='+str(disk)),
          retire_staging=True)
    return summarize_application(a)


def summarize_application(a):
    out = a.tree/'raw/usecase-applications'/a.run
    raw = out/'guest'
    if read(raw,'complete').strip() != 'complete': raise ValueError('incomplete guest')
    successful_operations(read(raw,'database-load.txt'), 'INSERT', a.records)
    if a.case == 'q3':
        successful_operations(read(raw,'peer-load.txt'), 'INSERT', min(a.records,10000))
    metrics = [('database',*row) for row in database_metrics(read(raw,'database.txt'),a.operations)]
    if a.case == 'q3':
        metrics += [('peer',*row) for row in database_metrics(read(raw,'peer.txt'),a.operations)]
    else:
        metrics += [('redis',*row) for row in redis_metrics(raw)]
    metrics += overlap_metrics(raw, 'redis' if a.case == 'q2' else 'peer')
    report = out/('diagnostic.csv' if a.observe_files else 'baseline.csv')
    with report.open('w') as stream:
        w=csv.writer(stream);w.writerow(('case','image','policy','application','metric','value','unit'))
        w.writerows((a.case,a.image,a.policy or 'unpublished',*row) for row in metrics)
    receipt = None
    if a.policy:
        receipt = json.loads(read(raw, 'publication.json'))
        if receipt['linked_entries'] != 1 or receipt['restored_entries'] != 1:
            raise ValueError('Database policy publication or detach failed; raw retained')
    print('Application run completed; policy='+(a.policy or 'unpublished')+
          ', publication scope=database cgroup when a policy is selected.')
    if a.observe_files: print('File tracing enabled: diagnostic rates include observer overhead.')
    print(report.read_text())
    return receipt


def witness_policy(a):
    raw = a.tree/'raw/usecase-applications'/a.run
    loader = current_loader(raw)
    def attempt(arm):
        settings = vars(a).copy()
        settings.update(policy=arm, run=a.run+'-'+arm)
        receipt = measure_application(argparse.Namespace(**settings), loader)
        return (arm,a.image,receipt['loaded_programs']['verified'],
                receipt['loaded_programs']['trusted'],receipt['linked_entries'],
                receipt['restored_entries'],str(raw.parent/(a.run+'-'+arm)))
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(attempt,('original','candidate')))
    with (raw/'load-lifecycle.csv').open('w') as stream:
        writer=csv.writer(stream)
        writer.writerow(('policy','image','verified_loaded','trusted_loaded','linked_entries',
                         'restored_entries','raw'))
        writer.writerows(rows)
    print((raw/'load-lifecycle.csv').read_text())
    print('LevelDB cgroup load lifecycle; per-file live update remains pending.')



def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--applications', type=Path, default=Path('/workspaces/store/apps/static'))
    p.add_argument('--case', choices=('q2', 'q3'), default='q3')
    p.add_argument('--cpu', default='host')
    p.add_argument('--policy', choices=('original','candidate'))
    p.add_argument('--image', choices=('native', 'aot'), default='native')
    p.add_argument('--run', required=True)
    p.add_argument('--observe-files', action='store_true',
                   help='untimed diagnostic: capture existing filemap/readahead tracepoints')
    p.add_argument('--records', type=int, default=2000000)
    p.add_argument('--operations', type=int, default=2000000)
    p.add_argument('--duration', type=int, default=60)
    p.add_argument('--read-ahead-kb', type=int,
                   help='existing device readahead control, applied before files open')
    p.add_argument('action', nargs='?', choices=('prepare', 'measure', 'witness', 'summarize'), default='measure')
    a = p.parse_args()
    if a.action == 'prepare':
        prepare_policy(a.tree, a.run, a.image)
        return
    if a.action == 'witness':
        witness_policy(a)
        return
    if a.action == 'summarize':
        summarize_application(a)
    else:
        measure_application(a)


if __name__ == '__main__': main()
