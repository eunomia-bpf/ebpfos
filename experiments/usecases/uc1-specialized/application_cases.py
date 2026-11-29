"""Real Q2/Q3 workloads, diagnostics and cgroup policy lifecycle dependency.

Reuse CORE's static base and the existing guest runner. Native/compiled here
names the boot image, not a claimed scope or policy. Historical lifecycle
actions publish before client startup. The application switch controller
publishes during a concurrent run and can observe finite file choices.
"""
import argparse
import bisect
from collections import Counter
import csv
import difflib
import gzip
import io
from importlib import import_module
import json
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import SETUP, require_static_binary
from experiments.perf.attribution.run import record_inputs
from tools.kvm_guest import guest
from tools.kvm_guest.observation import JitObservation
from tools.kvm_guest.rip_sampler import sample_rips, symbols_of
from tools.aot.compare_bodies import functions as image_functions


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


JIT_BEGIN = '''bb=/bin/busybox
target=@WITNESS_FUNCTION@
$bb stty -F /dev/ttyS0 raw -echo
$bb cat /proc/self/cgroup > /output/witness-controller.cgroup
set -- $($bb awk -F '\t' -v target="$target" '$1 == "jit" && $2 == target { print $3, $4, $5; exit }' /output/database.txt)
if [ "$#" -ne 3 ]; then
 echo 'JIT metadata unavailable' > /output/witness-error
 exit 125
fi
$bb printf 'USECASE_JIT_BEGIN 0 database %s %s %s %s %s\\n' "$1" "$2" "$3" "$target" "$$" > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_GO ] || exit 125
'''
JIT_END = '''/bin/busybox printf 'USECASE_JIT_DONE\\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_RELEASE ] || exit 125
/bin/busybox printf 'USECASE_JIT_CLOSE\\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_CLOSED ] || exit 125
'''


def launch(case, duration, observe_files=False, read_ahead_kb=None, policy=None, profile_kernel=False):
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
$bb cp /usr/local/bin/ycsb /data/ycsb
'''
    if observe_files:
        text += '''
$bb mkdir -p /trace
$bb mount -t tracefs tracefs /trace
echo 0 > /trace/tracing_on
echo 4096 > /trace/buffer_size_kb
echo 1 > /trace/options/record-tgid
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
$bb cat /trace/saved_tgids > /output/filemap-tgids.txt
$bb find /data -type f -exec /bin/busybox stat -c '%d %i %s %n' '{}' ';' > /output/data-files-after.txt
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
    if profile_kernel:
        for event in ('start', 'end'):
            point = '/bin/busybox cat /proc/uptime > /output/peer-'+event+'.uptime; '
            text = text.replace(point, point+'/bin/busybox echo USECASE_PROFILE_PEER_'+event.upper()+' > /dev/console; ')
    return text.replace('@DATABASE_COMMAND@', command) + '$bb dmesg > /output/dmesg\necho complete > /output/complete\n'


def profile_application(out, duration, boot, image_elf, *, roles=('DATABASE', 'PEER'),task_context=False):
    """Sample a bounded prefix of host-observed real application overlap."""
    interval = 0.1
    budget = max(1, math.ceil(duration / interval))
    rips, started, stop = [], threading.Event(), threading.Event()
    context_rows=[];task_observer=None;caller=None
    if task_context:
        from tools.kvm_guest.rip_sampler import TaskContext,OrcCaller
        task_observer=TaskContext(image_elf);caller=OrcCaller(image_elf)
    serial_seen = bytearray()
    events, observer = {}, {}

    def serial_callback(process, data):
        serial_seen.extend(data)
        for role in roles:
            for event in ('START', 'END'):
                name = role+'_'+event
                if name not in events and ('USECASE_PROFILE_'+name).encode() in serial_seen:
                    events[name] = time.monotonic()
        if all(role+'_START' in events for role in roles):
            started.set()
        if any(role+'_END' in events for role in roles):
            stop.set()
        del serial_seen[:-128]

    def collect(socket):
        while not stop.is_set() and not started.wait(0.1):
            pass
        if stop.is_set():
            return
        wall, cpu = time.monotonic(), time.thread_time()
        sampler_diagnostics = {}
        try:
            sample_rips(socket, budget, 0, rips, stop, interval,
                        diagnostics=sampler_diagnostics,task=task_observer,caller=caller,
                        slide=[0]if task_context else None,
                        records=context_rows if task_context else None)
            observer['sampler_exit_reason'] = ('overlap_end_or_shutdown' if stop.is_set() else
                'budget' if len(rips) >= budget*4 else 'incomplete_qmp_stream')
        except Exception as error:
            observer['sampler_error'] = repr(error)
        finally:
            observer['sampler_diagnostics'] = sampler_diagnostics
            observer['sampler_thread_cpu_seconds'] = time.thread_time()-cpu
            observer['sampler_wall_seconds'] = time.monotonic()-wall

    returned = False
    with tempfile.TemporaryDirectory(prefix='usecase-profile-', dir='/var/tmp') as control:
        socket = Path(control)/'qmp'
        sampler = threading.Thread(target=collect, args=(socket,), daemon=True)
        sampler.start()
        try:
            boot(('-qmp', f'unix:{socket},server=on,wait=off'), serial_callback)
            returned = True
        finally:
            stop.set()
            sampler.join(timeout=30)
            ended = any(role+'_END' in events for role in roles)
            valid = (returned and started.is_set() and ended and bool(rips) and
                     not sampler.is_alive() and 'sampler_error' not in observer and
                     observer.get('sampler_exit_reason') != 'incomplete_qmp_stream')
            observer.update(instrumented=True, aggregate_cpus=4,
                            requested_snapshots=budget, interval_seconds=interval,
                            rip_count=len(rips), phase_events=events,
                            overlap_end_observed=ended, sampling_valid=valid,
                            collection_valid=False, symbolization_status='pending',
                            window='bounded prefix of host-observed '+('/'.join(roles))+' execution',
                            attribution='all guest vCPUs, including concurrent services; not task-filtered',
                            event_timing='host serial polling; not exact guest task timestamps',
                            observer_cost_scope='sampler thread CPU only; excludes QEMU-side work and workload perturbation',
                            hit_requested_budget=len(rips) >= budget*4,
                            sampler_still_running=sampler.is_alive(),
                            symbolization='guest text symbol within image ELF function extent; other addresses unresolved')
            if task_context:
                observer.update(task_context=task_observer.context,
                    attribution='stopped-CPU current task and cgroup association; interrupts and deferred work remain separate causal questions',
                    stopped_for_observation=True,caller_slide_assumption=0,
                    timing_use='diagnostic only; pauses and observation costs included, no performance decision')
                with gzip.open(out/'kernel-profile-context.jsonl.gz','wt')as stream:
                    for row in context_rows:stream.write(json.dumps(row)+'\n')
            (out/'kernel-profile-rips.txt').write_text(''.join(f'{rip:x}\n' for rip in rips))
            (out/'kernel-profile.json').write_text(json.dumps(observer, indent=2)+'\n')
    summarize_profile(out,image_elf)


def summarize_profile(out,image_elf):
    """Symbolize retained guest samples without another boot."""
    observer=json.loads((out/'kernel-profile.json').read_text())
    rips=[int(line,16) for line in (out/'kernel-profile-rips.txt').read_text().splitlines()]
    try:
        symbols = out/'run/profile-kallsyms.gz'
        if not symbols.is_file():symbols=out/'guest/profile-kallsyms.gz'
        if rips and symbols.is_file():
            kallsyms = out/'kernel-profile-kallsyms.txt'
            kallsyms.write_bytes(gzip.decompress(symbols.read_bytes()))
            starts, names = symbols_of(kallsyms=kallsyms)
            definitions = image_functions(image_elf)
            offsets = Counter(address-definitions[name][0] for address,name in zip(starts,names)
                              if name in definitions)
            slide = offsets.most_common(1)[0][0] if offsets else None
            observer['image_slide_bytes'] = slide
            if slide is None:
                observer['collection_valid'] = False
                observer['symbol_error'] = 'image and guest text symbols could not be aligned'
            counts = Counter()
            for rip in rips:
                index = bisect.bisect_right(starts, rip)-1
                name = names[index] if index >= 0 else ''
                bounds = definitions.get(name)
                valid = (slide is not None and bounds and starts[index] == bounds[0]+slide
                         and rip < starts[index]+bounds[1])
                counts[name if valid else hex(rip)] += 1
            with (out/'kernel-profile.csv').open('w') as stream:
                writer = csv.writer(stream)
                writer.writerow(('symbol', 'samples'))
                writer.writerows(counts.most_common())
            observer['user_or_unknown_samples'] = sum(n for name,n in counts.items() if name.startswith('0x'))
            observer['collection_valid'] = observer['sampling_valid'] and slide is not None
            observer['symbolization_status'] = 'complete'
            context_path=out/'kernel-profile-context.jsonl.gz'
            if context_path.exists():
                groups=Counter();associated=0
                for line in gzip.open(context_path,'rt'):
                    row=json.loads(line);rip=row['registers']['RIP']
                    index=bisect.bisect_right(starts,rip)-1
                    name=names[index]if index>=0 else ''
                    bounds=definitions.get(name)
                    valid=(slide is not None and bounds and starts[index]==bounds[0]+slide and rip<starts[index]+bounds[1])
                    if not valid:continue
                    associated+=row.get('task_cgroup_id')is not None
                    address=row.get('caller',{}).get('call_site');parent=''
                    if address is not None:
                        i=bisect.bisect_right(starts,address)-1
                        parent=names[i]if i>=0 else ''
                        span=definitions.get(parent)
                        if not(span and starts[i]==span[0]+slide and address<starts[i]+span[1]):parent=''
                    groups[(row.get('task_cgroup_id'),row.get('task_comm'),name,parent,
                            row.get('task_observer_error',''))]+=1
                with(out/'kernel-profile-context.csv').open('w')as stream:
                    writer=csv.writer(stream);writer.writerow(('cgroup_id','comm','symbol','caller','observer_error','samples'))
                    writer.writerows((*key,n)for key,n in groups.most_common())
                observer['kernel_samples_with_task_cgroup']=associated
        else:
            observer['symbolization_status'] = 'unavailable'
    except Exception as error:
        observer['collection_valid'] = False
        observer['symbolization_status'] = 'failed'
        observer['symbol_error'] = repr(error)
        raise
    finally:
        (out/'kernel-profile.json').write_text(json.dumps(observer, indent=2)+'\n')
    if not observer['collection_valid']:
        raise ValueError('kernel profile incomplete; raw artifacts retained')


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


def storage_metrics(raw):
    """Guest counters bracket only the timed reads, before integrity scans."""
    before, after = (dict(line.split() for line in read(raw, 'vmstat-'+edge).splitlines())
                     for edge in ('before', 'after'))
    rows = [('device_read_ahead', int(read(raw,'read-ahead-kb').strip()), 'KiB')]
    for key, unit in (('pgpgin','KiB'), ('pgmajfault','faults'),
                      ('workingset_refault_file','pages')):
        rows.append((key, int(after[key])-int(before[key]), unit))
    return rows


def application_series(raw, out, case):
    """Retain upstream interval/cumulative semantics without merging percentiles."""
    rows = []
    applications = ('database', 'peer') if case == 'q3' else ('database',)
    pattern = (r'(?m)^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d '
               r'(\d+) sec: \d+ operations; \[READ: ([^\]]+)\]')
    for app in applications:
        for sample, (seconds, payload) in enumerate(re.findall(pattern, read(raw, app+'.txt'))):
            fields = dict(item.split('=', 1) for item in payload.split())
            for metric, key, unit in (('successful_reads','Count','operations'),
                                      ('read_p99','99','us')):
                rows.append((app, app+'.txt', seconds, sample, metric, fields[key],
                             unit, 'cumulative_since_application_start'))
    if case == 'q2':
        data = json.loads(read(raw, 'redis.json'))
        series = data['ALL STATS']['Totals']['Time-Serie']
        for sample, (seconds, fields) in enumerate(sorted(series.items(), key=lambda kv:int(kv[0]))):
            for metric, key, unit in (('completed_operations','Count','operations'),
                                      ('p99','p99.00','ms')):
                rows.append(('redis', 'redis.json', seconds, sample, metric, fields[key],
                             unit, 'one_second_bucket'))
    with (out/'application-series.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('application','source','application_elapsed_seconds','sample',
                         'metric','value','unit','aggregation'))
        writer.writerows(rows)


def proposal_work(tree, sync_only=False):
    root = tree/'inputs/usecases/application-readaround'
    return root/'sync-only' if sync_only else root


def policy_source(original, sync_only=False):
    changed = original.replace(
        'ra->start = max_t(long, 0, vmf->pgoff - ra->ra_pages / 2);',
        'ra->start = max_t(long, 0, vmf->pgoff - 2);').replace(
        'ra->size = ra->ra_pages;', 'ra->size = 4;').replace(
        'ra->async_size = ra->ra_pages / 4;',
        'ra->async_size = '+('0;' if sync_only else '1;'))
    if sync_only:
        changed = changed.replace(
            '\tif (folio_test_readahead(folio)) {\n'
            '\t\tfpin = maybe_unlock_mmap_for_io(vmf, fpin);\n'
            '\t\tpage_cache_async_ra(&ractl, folio, ra->ra_pages);\n'
            '\t}\n', '')
    return changed


def prepare_policy(tree, run, image, sync_only=False, jit_witness=False,
                   witness_function='filemap_fault', witness_package=None):
    """Compile a policy candidate and its original using the shared proposal path."""
    from tools.aot.outputs import write_if_changed
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare as package
    if jit_witness:
        # Retain the original IR, but bind operations to the image being booted.
        # A prepared object can predate a relink that changes its BTF IDs.
        from tools.aot.bind_koperations import target_bindings, relocate
        from tools.aot.frames import frames
        entries = json.loads((tree/'inputs/prepared/entries.json').read_text())
        original = [entry for entry in entries if entry['target'] == witness_function]
        work = (Path(witness_package).parent if witness_package is not None else
                tree/'inputs/usecases/application-execution-witness')
        raw = tree/'raw/usecase-applications'/run
        work.mkdir(parents=True, exist_ok=True)
        def rebind(item):
            index, entry = item
            source = Path(entry['object'])
            ir = Path(entry.get('ir') or source.parent/'load.bc')
            bindings = target_bindings(ir, entry['program'],
                tree/'inputs'/(image+'.vmlinux'), raw/('binding-'+str(index)),
                census=tree/'compiler/census-unit', ids=tree/'compiler/koperation-ids')
            obj = work/('program-'+str(index)+'.o')
            relocate(source, obj, bindings, codegen=tree/'compiler/bpf-codegen',
                     ir=ir, pool_namespace=source.parent.name, source_invariants=True)
            return dict(entry, object=str(obj))
        with ThreadPoolExecutor(max_workers=max(1, len(original))) as pool:
            rebound = list(pool.map(rebind, enumerate(original)))
        package(rebound, work/'package', frame_reader=frames)
        print(f'Prepared the current original {witness_function} for an untimed execution witness.')
        return
    work = proposal_work(tree, sync_only)
    raw = tree/'raw/usecase-applications'/run
    work.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    original = (ROOT/'kernel/mm/filemap.c').read_text()
    changed = policy_source(original, sync_only)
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
    bind_policy_target(tree, image, raw, sync_only)
    print('Prepared mmap readaround candidate and original control; publication pending.')
    print('candidate entries:', len(entries), 'control entries:', len(control))



def bind_policy_target(tree, image, raw, sync_only=False):
    if image == 'native':
        return
    from tools.toolchain import path as tool_path
    from tools.aot.bind_koperations import relocate
    from tools.aot.frames import frames
    from runtime.link.image import prepare as package
    work = proposal_work(tree, sync_only)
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


def current_loader(raw, name='image-link'):
    from tools.toolchain import HOME
    return HOME/'llvm-bpf/bin'/name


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


def inject_debug_list_fault(observer,row):
    """Transient fault in an untimed guest; restore data at the checker return.

    This observes Linux's existing list checker. Debugger repair and the
    forced successful return are explicit harness actions, not kernel recovery.
    """
    def register(name,blob):
        observer.register_number(name)
        offset,width=observer.offsets[name]
        return int.from_bytes(bytes.fromhex(blob[offset*2:(offset+width)*2]),'little')
    def memory(address):
        return bytes.fromhex(observer.request(f'm{address:x},8'))
    def write(address,data):
        return observer.request(f'M{address:x},{len(data):x}:'+data.hex())
    fault=dict(method='debugger changes prev->next during Linux list-del validation; '
               'repairs the link and forces true at return so the original unlink can finish')
    row['debug_fault']=fault
    restore=None;return_address=None
    try:
        entry=register('rdi',row['registers_reply'])
        stack=register('rsp',row['registers_reply'])
        previous=int.from_bytes(memory(entry+8),'little')
        original=memory(previous)
        fault.update(entry=entry,previous=previous,original=original.hex())
        if int.from_bytes(original,'little')!=entry:
            fault['observation']='pre-existing link differs; transient fault not applied'
            return
        return_address=int.from_bytes(memory(stack),'little')
        changed=(entry+8).to_bytes(8,'little')
        fault.update(return_address=return_address,changed=changed.hex())
        fault['write_reply']=write(previous,changed);restore=(previous,original)
        fault['entry_remove_reply']=observer.request(f'z1,{row["address"]:x},1')
        fault['return_arm_reply']=observer.request(f'Z1,{return_address:x},1')
        if fault['write_reply']!='OK' or fault['return_arm_reply']!='OK':return
        observer.send('c')
        while True:
            returned=observer.read_stop(dict(address=return_address,length=1),observer.receive())
            fault['return_stop']=returned
            if not returned['hardware_hit']:return
            if returned.get('task_pid')==row.get('task_pid'):break
            fault.setdefault('other_return_hits',[]).append(returned)
            observer.request(f'z1,{return_address:x},1')
            observer.request('Hc'+returned.get('gdb_thread','-1'))
            observer.send('s');returned['step_stop']=observer.receive()
            observer.request('Hc-1');observer.request(f'Z1,{return_address:x},1');observer.send('c')
        result=register('rax',returned['registers_reply'])
        fault.update(checker_return=result,checker_returned_false=(result & 255)==0)
        fault['restore_reply']=write(previous,original);restore=None
        fault['forced_true_reply']=observer.request('P'+format(observer.register_number('rax'),'x')+'='+
                                                    (1).to_bytes(8,'little').hex())
    except Exception as error:fault['error']=str(error)
    finally:
        if restore:
            try:fault['restore_reply']=write(*restore)
            except Exception as error:fault['restore_error']=str(error)
        if return_address:
            try:fault['return_remove_reply']=observer.request(f'z1,{return_address:x},1')
            except Exception as error:fault['return_remove_error']=str(error)


def observed_jit_boot(tree,image,out,boot,comm,on_hit=None):
    """Shared serial/RSP handshake for finite, untimed body observations."""
    with tempfile.TemporaryDirectory(prefix='usecase-jit-', dir='/var/tmp') as control:
        observer = JitObservation(Path(control)/'gdb', out)
        observer.on_hit=on_hit
        from tools.aot.tasks import struct_members
        scoped = import_module('experiments.usecases.component-composition.scoped')
        offsets=struct_members(tree/'inputs/native.vmlinux',dict(task_struct=['comm','pid','tgid']))
        observer.task_context = dict(
            pid_offset=offsets['task_struct.pid'],tgid_offset=offsets['task_struct.tgid'],
            percpu_offset=scoped.current_task_offset(tree, image),
            expected_comm=comm,
            comm_offset=offsets['task_struct.comm'])
        pending = bytearray()

        def observe(process, data):
            pending.extend(data)
            while b'\n' in pending:
                line, _, rest = pending.partition(b'\n')
                pending[:] = rest
                line = line.decode(errors='replace').strip()
                line = line[line.find('USECASE_JIT_'):] if 'USECASE_JIT_' in line else line
                reply = None
                if line.startswith('USECASE_JIT_BEGIN '):
                    observer.begin(line.split()[1:])
                    reply = b'USECASE_JIT_GO\n'
                elif line == 'USECASE_JIT_DONE':
                    observer.end()
                    reply = b'USECASE_JIT_RELEASE\n'
                elif line == 'USECASE_JIT_CLOSE':
                    observer.close()
                    reply = b'USECASE_JIT_CLOSED\n'
                if reply:
                    process.stdin.write(reply)
                    process.stdin.flush()
        try:
            boot(('-gdb', f'unix:{observer.path},server=on,wait=off'), observe)
        finally:
            observer.save()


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
    worker_script = DATABASE_WORKER
    if getattr(a, 'jit_witness', False):
        begin = JIT_BEGIN.replace('@WITNESS_FUNCTION@', shlex.quote(a.witness_function))
        worker_script = worker_script.replace('/usr/local/bin/ycsb -run',
                                              begin+'/usr/local/bin/ycsb -run', 1)
        point = '/bin/busybox cat /proc/uptime > /output/database-end.uptime\n'
        worker_script = worker_script.replace(point, JIT_END+point, 1)
    if a.case == 'q3':
        worker_script = worker_script.replace('/usr/local/bin/ycsb -run', '/data/ycsb -run')
    if getattr(a, 'profile_kernel', False):
        point = '/bin/busybox cat /proc/uptime > /output/database-start.uptime\n'
        worker_script = worker_script.replace(point,
            '/bin/busybox cat /proc/kallsyms > /output/profile-kallsyms\n'+point+
            '/bin/busybox echo USECASE_PROFILE_DATABASE_START > /dev/console\n')
        point = '/bin/busybox cat /proc/uptime > /output/database-end.uptime\n'
        worker_script = worker_script.replace(point, point+
            '/bin/busybox echo USECASE_PROFILE_DATABASE_END > /dev/console\n')
    worker.write_text(worker_script)
    files[worker.name] = worker
    if a.policy:
        loader = loader or current_loader(out)
        require_static_binary(loader)
        files['usr/local/bin/image-link'] = loader
        work = proposal_work(a.tree, getattr(a, 'sync_only', False))
        package = (work/('aot-'+a.policy)/'package' if a.image == 'aot' else
                   work/('original/package' if a.policy == 'original' else 'package'))
        if getattr(a, 'jit_witness', False):
            package = a.tree/'inputs/usecases/application-execution-witness/package'
        files.update({'candidate/'+p.name: p.resolve() for p in package.iterdir() if p.is_file()})
    script = launch(a.case, a.duration, a.observe_files, a.read_ahead_kb, a.policy, getattr(a, "profile_kernel", False))
    (out/'launch.sh').write_text(script)
    subprocess.run(['sh','-n',out/'launch.sh'], check=True)
    record_inputs(a.tree, out, 4, extra=[Path(__file__),out/'launch.sh',*files.values()])
    from tools.common import file_lock
    scratch = a.tree/'scratch/usecase-database'
    scratch.mkdir(parents=True, exist_ok=True)
    # One disposable working disk for this tree's active configuration.
    # Serialize users of the disk; the shared tree's job lock is not used here.
    with file_lock(scratch/'disk.lock'):
        disk = scratch/'database.ext4'
        with disk.open('wb') as stream: stream.truncate(8*1024**3)
        subprocess.run(['mkfs.ext4','-q','-F',disk], check=True)
        def boot(extra=(), callback=None):
            guest(out/'staging', out, a.tree/'inputs'/(a.image+'.bzImage'), files,
                  script, 'guest', memory_mib=2048, cpus=4, timeout_seconds=3600,
                  extra_qemu_args=('-cpu',a.cpu,
                                   '-drive','if=virtio,format=raw,cache=none,file='+str(disk))+extra,
                  on_serial=callback, retire_staging=True)
        if getattr(a, 'profile_kernel', False):
            profile_application(out, a.duration, boot, a.tree/'inputs'/(a.image+'.vmlinux'))
        elif getattr(a, 'jit_witness', False):
            observed_jit_boot(a.tree,a.image,out,boot,'ycsb')
        else:
            boot()
        return summarize_application(a)


def execution_loads(raw):
    """Use accepted bpf_prog_info stdout tiers, independent of verdict labels."""
    accepted = {int(pid): tier for tier, pid in re.findall(
        r'^loaded\t[^\t]+\t(verified|trusted)\t(\d+)\t\d+$',
        read(raw, 'database.txt'), re.MULTILINE)}
    if not accepted:
        return None
    return {tier: sum(value == tier for value in accepted.values())
            for tier in ('verified', 'trusted')}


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
    metrics += [('kernel',*row) for row in storage_metrics(raw)]
    actual_loads = execution_loads(raw) if a.policy else None
    if actual_loads:
        metrics += [('kernel','execution_'+tier+'_loaded',count,'programs')
                    for tier,count in actual_loads.items()]
    if a.policy:
        variant = ('original-function:'+a.witness_function if getattr(a,'jit_witness',False)
                   else 'sync-only' if getattr(a,'sync_only',False) else 'readaround')
        metrics += [('kernel','policy_variant',variant,'configuration')]
    application_series(raw, out, a.case)
    profiled = (out/'kernel-profile.json').is_file()
    witnessed = getattr(a, 'jit_witness', False)
    report = out/('diagnostic.csv' if a.observe_files or profiled or witnessed else 'baseline.csv')
    with report.open('w') as stream:
        w=csv.writer(stream);w.writerow(('case','image','policy','application','metric','value','unit'))
        w.writerows((a.case,a.image,a.policy or 'unpublished',*row) for row in metrics)
    receipt = None
    if a.policy:
        receipt = json.loads(read(raw, 'publication.json'))
        receipt['execution_loaded_programs'] = actual_loads
        if receipt['linked_entries'] != 1 or receipt['restored_entries'] != 1:
            raise ValueError('Database policy publication or detach failed; raw retained')
    print('Application run completed; policy='+(a.policy or 'unpublished')+
          ', publication scope=database cgroup when a policy is selected.')
    if a.observe_files: print('File tracing enabled: diagnostic rates include observer overhead.')
    if profiled: print('Kernel RIP sampling enabled: diagnostic rates include observer overhead.')
    if witnessed: print('Debugger execution witness enabled: all rates are untimed diagnostics.')
    print(report.read_text())
    return receipt


def verify_policy(a):
    """Reuse the normal-only exporter; never publish or export JIT bodies."""
    raw = a.tree/'raw/usecase-applications'/a.run
    driver = current_loader(raw, 'image_export')
    work = proposal_work(a.tree, getattr(a, 'sync_only', False))
    def attempt(arm):
        package = (work/('aot-'+arm)/'package' if a.image == 'aot' else
                   work/('original/package' if arm == 'original' else 'package'))
        out = raw/arm
        out.mkdir(parents=True, exist_ok=True)
        record_inputs(a.tree, out, 4, extra=[Path(__file__),package/'files.json'])
        command = [sys.executable, '-m', 'tools.aot.export',
                   '--files',str(package/'files.json'),'--driver',str(driver),
                   '--kernel-image',str(a.tree/'inputs'/(a.image+'.bzImage')),
                   '--run',str(out/'run'),'--output',str(out/'verdicts'),
                   '--native',str(a.tree/'inputs/native.vmlinux'),
                   '--objtool',str(a.tree/'build/tools/objtool/objtool'),
                   '--config',str(a.tree/'build/.config'),
                   '--source-config',str(a.tree/'build/.config'),
                   '--verify-only','--memory-mib','2048','--cpus','4','--load-jobs','0']
        with (out/'exporter.log').open('w') as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        path = out/'verdicts/verifications.json'
        verdicts = json.loads(path.read_text()) if path.is_file() else []
        return [(arm,result.returncode,row['function'],row['status'],
                 row['load_error'],row['first_diagnostic'],str(out)) for row in verdicts] or [
                 (arm,result.returncode,'','incomplete','','',str(out))]
    with ThreadPoolExecutor(max_workers=2) as pool:
        groups = list(pool.map(attempt,('original','candidate')))
    with (raw/'normal-verification.csv').open('w',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(('policy','exporter_returncode','function','status',
                         'load_error','first_diagnostic','raw'))
        writer.writerows(row for group in groups for row in group)
    print((raw/'normal-verification.csv').read_text())


def witness_policy(a):
    raw = a.tree/'raw/usecase-applications'/a.run
    loader = current_loader(raw)
    def attempt(arm):
        settings = vars(a).copy()
        settings.update(policy=arm, run=a.run+'-'+arm)
        receipt = measure_application(argparse.Namespace(**settings), loader)
        actual = receipt['execution_loaded_programs'] or {}
        return (arm,a.image,actual.get('verified'),
                actual.get('trusted'),receipt['linked_entries'],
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



def timed_application_command(script, app):
    """The established measured command, excluding its separate warmup."""
    prefix, output = {'nginx': ('wrk ', '/output/nginx.txt'),
                      'redis': ('redis-benchmark ', '/output/redis.csv'),
                      'database': ('pgbench ', '/output/database.txt')}[app]
    return next(line for line in script.splitlines()
                if line.startswith(prefix) and output in line)


def prepare_switches(a):
    """Prepare existing application inputs and actual selection boundaries.

    No guest or publication runs here. Keep the established workload commands
    and their parameters; CORE's transaction will supply the switch itself.
    """
    from experiments.perf.attribution.applications import application_files, application_launch
    out = a.tree/'raw/usecase-applications'/a.run
    out.mkdir(parents=True, exist_ok=True)
    scopes = {
        'nginx': dict(file='/tmp/nginx/html/index.html',
                      expected_path='tmpfs sendfile: shmem_file_operations.splice_read; engagement still needs a run',
                      process='/tmp/nginx/nginx.pid names the master; select actual worker tasks',
                      request='HTTP request boundaries on persistent connections; a worker or socket can carry multiple requests',
                      peer='another file in the same worker and filesystem',
                      integrity='exact response bytes and completed/failed HTTP requests across publication and withdrawal'),
        'redis': dict(file=None, expected_path='TCP receive and epoll on the server socket; engagement still needs a run',
                      process='/tmp/redis/server.pid; client PID does not select the server syscall path',
                      request='Redis command boundaries on a persistent connection; a connection can carry multiple commands',
                      peer='another connection in the same Redis process',
                      integrity='successful SET/GET replies plus stored values; benchmark request totals alone are insufficient'),
        'database': dict(file='/tmp/pg/data/pg_wal/',
                         expected_path='PostgreSQL WAL writes; identify the live WAL file and writer before binding',
                         process='actual PostgreSQL backend or WAL writer; pgbench PID is a client',
                         request='transaction boundaries and owning backend; shared WAL writes can serve several backends',
                         peer='unselected backend on the same database',
                         integrity='standard pg_amcheck after clients finish and before database shutdown')}
    def prepare(app):
        tools = ('pg_amcheck',) if app == 'database' else ()
        files = application_files(a.applications, (app,), 'postgres', postgres_tools=tools)
        # These are the existing attribution workload parameters. Export each
        # script unchanged; no new co-run or switching benchmark is implied.
        script = application_launch((app,), 'postgres', 5, 30, 1000000,
                                    postgres_integrity=app == 'database')
        subprocess.run(['bash', '-n'], input=script, text=True, check=True)
        launch = out/(app+'-launch.sh')
        launch.write_text(script)
        return app, dict(launch=str(launch), timed_commands=[timed_application_command(script, app)],
                         selection=scopes[app], files={name:str(path) for name,path in files.items()}), files
    with ThreadPoolExecutor(max_workers=3) as workers:
        prepared = list(workers.map(prepare, scopes))
    manifest = dict(scope='preparation only; existing standalone workload commands',
                    publication='CORE per-object/per-task transaction pending integration',
                    switch_points=['after warmup with clients active', 'publish selected scope',
                                   'withdraw while the same clients remain active',
                                   'finish clients, then check integrity'],
                    applications={app: spec for app,spec,_ in prepared})
    path = out/'switch-points.json'
    path.write_text(json.dumps(manifest, indent=2)+'\n')
    inputs = {source for _,_,files in prepared for source in files.values()}
    record_inputs(a.tree, out, 'preparation only', extra=(Path(__file__), path,
                  *(Path(spec['launch']) for _,spec,_ in prepared), *inputs))
    print(json.dumps(dict(manifest=str(path), applications=list(scopes),
                          launch_syntax='passed', execution='pending', publication='pending')))


def map_create_evidence(a):
    """Read the actual per-function load, separate from the aggregate rc."""
    from tools.common import write_csv
    out = a.map_create_out
    out.mkdir(parents=True, exist_ok=True)
    live = a.tree/'raw/measure-20261120T201822Z/live'
    rows = []
    for arm in ('runtime', 'aot'):
        for batch, name in [('batch-008-c07', 'map_create'),
                            ('batch-016-c12', 'bpf_ebpfos_x86_wbnoinvd')]:
            path = live/arm/batch/'run/transaction.json.gz'
            data = json.loads(gzip.decompress(path.read_bytes()))
            function = next(f for f in data['functions'] if f['function'] == name)
            load = function['copies'][0]['load']
            rows.append(dict(arm=arm, batch=batch, function=name,
                transaction_returncode=data['returncode'], load_error=load['load_error'],
                program_id=load['program_id'], target_btf_id=load.get('target_btf_id'),
                publication_record=load.get('publication') is not None,
                execution_tier=load.get('execution_tier', ''), raw=str(path)))
    write_csv(out/'results.csv', rows)
    plan = a.tree/'inputs/prepared/image.tsv'
    hints = [line for line in plan.read_text().splitlines() if line.split('\t')[2] == 'map_create']
    summary = dict(rows=rows, restored_plan=str(plan), map_create_rows=hints,
        distinction='map_create loaded successfully but table-only plan did not ask for text publication. '
                    'The aggregate -524 is the other batch wbnoinvd BPF_PROG_LOAD failure, not map_create.',
        remedy='Prepare only the approved map_create component version, with a text entry plan, '
               'and hold its global entry link while case4 runs. No unrelated full-image reload or image build.')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def prepare_map_create(a):
    """Compile the one approved component change; reuse every image input/tool."""
    from runtime.link.source_proposal import original_facts, prepare as proposal
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from tools.aot.outputs import write_if_changed
    from importlib import import_module
    spans = import_module('experiments.usecases.component-composition.alternate').scan
    tree, out = a.tree.resolve(), a.map_create_out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if (out/'preparation.json').exists():
        from zipfile import ZipFile,ZIP_DEFLATED
        import time
        paths=sorted(path for path in out.rglob('*') if path.is_file() and path.suffix!='.zip')
        with ZipFile(out/('before-'+str(time.time_ns())+'.zip'),'w',compression=ZIP_DEFLATED) as saved:
            for path in paths:saved.write(path,str(path.relative_to(out)))
    if a.map_create_entry != 'map_create' or a.map_create_register_abi:
        # The AOT syscall wrapper calls private compiled copies of __sys_bpf
        # and map_create. Reuse the already captured one-line-fixed Source
        # input and package its syscall holder, including those callees.
        baseline = next(entry for entry in json.loads((tree/'inputs/prepared/entries.json').read_text())
                        if entry.get('target') == a.map_create_entry)
        codegen = tree/'compiler/bpf-codegen'
        facts = original_facts([baseline], codegen, out/'baseline-facts')
        source = tree/'raw/case4-map-create-20261122/component/source.bc'
        if a.map_create_register_abi:
            from tools.toolchain import HOME
            projected=out/'source-register-abi.bc'
            subprocess.run([str(HOME/'llvm-bpf/bin/native-source-names'),'--source-register-abi',
                str(source),str(projected),str(out/'source-register-abi.json')],check=True)
            source=projected
        functions=(['map_create'] if a.map_create_entry=='map_create' else
                   ['map_create','__sys_bpf',a.map_create_entry])
        entries = proposal(tree, Path('kernel/bpf/.syscall.o.cmd'),
            functions, out/'component',
            bitcode=source, targets=[a.map_create_entry], direct_call_closure=True,
            codegen_options=('--source-invariants-from='+str(facts),))
        results = {}
        for image in ('native', 'aot'):
            resolver = TargetBindings(tree/('inputs/'+image+'.vmlinux'),
                census=tree/'compiler/census-unit', ids=tree/'compiler/koperation-ids')
            bind([dict(entry, text_target=True) for entry in entries], resolver, out/image,
                codegen=codegen, original_entries=[baseline], bind_pools=True, jobs=4)
            results[image] = str(out/image/'files.json')
        (out/'preparation.json').write_text(json.dumps(dict(packages=results, source_ir=str(source),
            source_change='same approved one-line operations-map capability case',
            publication_entry=a.map_create_entry, component_source_compilations=0,
            source_register_projection='LLVM deadargelim' if a.map_create_register_abi else None,
            image_build=False, publication='unobserved'), indent=2)+'\n')
        print(json.dumps(results))
        return
    path = 'kernel/bpf/syscall.c'
    original = (tree/'kernel'/path).read_text()
    _, begin, end = next(span for span in spans(original) if span[0] == 'map_create')
    body = original[begin:end].replace('\tcase BPF_MAP_TYPE_STRUCT_OPS:\n',
        '\tcase BPF_MAP_TYPE_STRUCT_OPS:\n\tcase BPF_MAP_TYPE_OPERATIONS:\n', 1)
    updated = original[:begin]+body+original[end:]
    source = out/'source'/path
    source.parent.mkdir(parents=True, exist_ok=True)
    write_if_changed(source, updated)
    (out/'source.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),
        updated.splitlines(True), fromfile='c6426300d8/'+path, tofile='map-create-version/'+path)))
    baseline = next(entry for entry in json.loads((tree/'inputs/prepared/entries.json').read_text())
                    if entry.get('target') == 'map_create')
    codegen = tree/'compiler/bpf-codegen'
    facts = original_facts([baseline], codegen, out/'baseline-facts')
    entries = proposal(tree, Path('kernel/bpf/.syscall.o.cmd'), ['map_create'], out/'component',
        source=source, codegen_options=('--source-invariants-from='+str(facts),))
    # This version asks for global text publication, unlike the old image's
    # table-only delivery row. The running kernel decides the actual link.
    entries = [dict(entry, text_target=True) for entry in entries]
    results = {}
    for image in ('native', 'aot'):
        resolver = TargetBindings(tree/('inputs/'+image+'.vmlinux'),
            census=tree/'compiler/census-unit', ids=tree/'compiler/koperation-ids')
        bind(entries, resolver, out/image, codegen=codegen,
             original_entries=[baseline], bind_pools=True, jobs=4)
        results[image] = str(out/image/'files.json')
    (out/'preparation.json').write_text(json.dumps(dict(packages=results,
        source_change='one case BPF_MAP_TYPE_OPERATIONS line in map_create capability switch',
        image_build=False, component_source_compilations=1, publication='unobserved'), indent=2)+'\n')
    print(json.dumps(results))


def with_map_create_version(a, out, files, script, *, name="map-create", keep_published=False):
    """Keep the global map_create link alive through the existing case4 child."""
    if not a.map_create_package:
        return script
    from tools.toolchain import HOME
    files['usr/local/bin/image-link'] = HOME/'llvm-bpf/bin/image-link'
    mapping = json.loads((a.map_create_package/'files.json').read_text())
    files.update({name+'/'+key: Path(path) for key, path in mapping.items()})
    child = out/('after-'+name+'.sh')
    child.write_text(script)
    files[child.name] = child
    wrapper = '''exec 2>/output/map-create-controller.stderr
set +e
# This wrapper starts an image-link of its own; the retained-version holder
# inside the nested one opens a descriptor per loaded program. image-link
# restores the limit it inherits before exec, so raise it here as well as in
# SETUP. Hard limit first, then soft: a guest starts at
# RLIMIT_NOFILE soft 1024 / hard 4096 (INR_OPEN_CUR / INR_OPEN_MAX in
# kernel/include/uapi/linux/fs.h), so raising the soft limit to 65535 first
# fails EINVAL and kills the script (job 1678). Repeat because a raised hard
# limit only lifts the soft one's ceiling, and stay tolerant so a kernel cap
# that refuses the hard limit still leaves the wrapper running.
ulimit -Hn 65535 || :
ulimit -Sn 65535 || :
ulimit -Hn 65535 || :
/usr/local/bin/image-link --result /output/map-create-publication.json \\
 /map-create/image.tsv -- /bin/busybox sh /after-map-create.sh
status=$?
echo "$status" > /output/map-create-publication.rc
exit "$status"
'''.replace('map-create', name)
    if keep_published:
        # Run the owner independently of the arm shell. Its link and program
        # FDs remain installed until the VM stops, including guest export.
        begin = wrapper.index('/usr/local/bin/image-link --result')
        return wrapper[:begin] + (
            '/usr/local/bin/image-link --result /output/'+name+'-publication.json '
            '/'+name+'/image.tsv -- /bin/busybox sh -c '+shlex.quote(
                '/bin/busybox touch /output/'+name+'.ready; '
                'while :; do /bin/busybox sleep 3600; done')+
            ' > /output/'+name+'-controller.stdout &\nrepair_pid=$!\n'
            'while [ ! -e /output/'+name+'.ready ] && kill -0 "$repair_pid" 2>/dev/null; '
            'do /bin/busybox sleep .05; done\n'
            'if [ ! -e /output/'+name+'.ready ]; then wait "$repair_pid"; exit $?; fi\n'
            '/bin/busybox sh /after-'+name+'.sh\n')
    return wrapper



def operations_update_trace(tree, image):
    """Observe the unchanged update path in an untimed diagnostic guest."""
    from tools.aot.tasks import struct_members
    from runtime.measure.native_trace import capture_start, capture_end
    offsets = struct_members(tree/'inputs'/(image+'.vmlinux'),
        dict(bpf_map=['map_type', 'key_size', 'value_size'],
             ebpfos_operations=['original', 'fields', 'field_count']))
    fields = ' '.join(name+'=+'+str(offset)+'($arg1):u32' for name, offset in
        ((name, offsets['bpf_map.'+name]) for name in ('map_type','key_size','value_size')))
    probes = [
        ('sys_update', 'map_update_elem attr=$arg1:x64 fd=+0($arg1):u32 key=+8($arg1):x64 value=+16($arg1):x64 flags=+24($arg1):x64'),
        ('update_value', 'bpf_map_update_value map=$arg1:x64 '+fields+' fd184=+184($arg4):u64'),
        ('operations', 'bpf_operations_update map=$arg1:x64 key=$arg2:x64 value=$arg3:x64 flags=$arg4:x64 fd184=+184($arg3):u64 count=+'
            +str(offsets['ebpfos_operations.field_count'])+'($arg1):u32 original=+'
            +str(offsets['ebpfos_operations.original'])+'($arg1):x64'),
        ('program', '__bpf_prog_get fd=$arg1:u32'),
        ('native_read', 'ebpfos_ptview_read_native from=$arg2:x64 size=$arg3:u64')]
    returns = [('sys_update','map_update_elem'),('update_value','bpf_map_update_value'),
        ('operations','bpf_operations_update'),('program','__bpf_prog_get'),
        ('native_read','ebpfos_ptview_read_native'),('method','bpf_method_program_address')]
    lines = ['trace_root=/sys/kernel/tracing', '/bin/busybox mkdir -p "$trace_root"',
        '[ -e "$trace_root/kprobe_events" ] || /bin/busybox mount -t tracefs tracefs "$trace_root"',
        'echo 0 > "$trace_root/tracing_on"']
    events = []
    for kind, rows in [('p', probes), ('r', returns)]:
        for name, function in rows:
            event = name+('_ret' if kind == 'r' else '')
            definition = kind+':case4/'+event+' '+function+(' result=$retval:s64' if kind == 'r' else '')
            lines += ['printf "%s\\n" '+shlex.quote(definition)+' >> "$trace_root/kprobe_events" 2>> /output/operations-probe.stderr',
                      'echo "$? '+event+'" >> /output/operations-probe.rc']
            events.append('case4/'+event)
    # Diagnostics report setup failures rather than changing the application.
    start = 'set +e\n'+'\n'.join(lines)+'\n'+capture_start(events)+'set -e\n'
    stop = capture_end('operations-update')
    return start+"trap "+shlex.quote(stop)+" EXIT\n"


def switch_workload(a, execute=False):
    """Parallel existing workloads and a mid-run existing-loader lifecycle.

    Without a package this is a co-run control, never publication evidence.
    A supplied package selects server cgroups or the global view; neither
    process membership nor a retained socket proves request-boundary selection.
    """
    from experiments.perf.attribution.applications import application_files, application_launch, parse
    peer_services=getattr(a,'peer_services',False)
    verified_option='--load-verified-tiers ' if getattr(a,'load_verified_tiers',False) else ''
    apps = ('nginx', 'peer', 'database') if peer_services else ('nginx','redis','database')
    out = a.tree/'raw/usecase-applications'/a.run
    out.mkdir(parents=True, exist_ok=True)
    files = application_files(a.applications, tuple(app for app in apps if app!='peer'), 'postgres', postgres_tools=('pg_amcheck',))
    build_disk = getattr(a, 'build_data_disk', None)
    requested_build_path = getattr(a, 'build_cgroup_path', None)
    build_path = (str(requested_build_path) if requested_build_path is not None else
                  '/sys/fs/cgroup/case4-'+a.switch_application+'/case4-build'
                  if a.switch_package else '/sys/fs/cgroup/case4-build')
    hold_services=bool(build_disk or getattr(a,'container_hook',None) or getattr(a,'service_data_disk',None))
    if build_disk:
        from experiments.perf.attribution.compilation import DISK_SETUP, stage_files, disk_args
        files.update(stage_files())
    footer = '\necho done > /output/done\ndmesg > /output/dmesg\n'
    startup = {'nginx': 'nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf\n',
               'redis': 'redis-server --bind ',
               'database': "su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -l /tmp/pg/server.log"}

    def worker(app):
        source_app='nginx' if app=='peer' else app
        original = application_launch((source_app,), 'postgres', 5, 30, 1000000,
                                      postgres_integrity=app == 'database')
        command = timed_application_command(original, source_app)
        body = original.removeprefix(SETUP).removesuffix(footer)
        body = body.replace(startup[source_app], 'in_server_scope '+startup[source_app], 1)
        if source_app == 'nginx':
            # Keep the benchmark's zero-filled index unchanged. A separate
            # correctness input catches a version which merely returns zeros.
            server = 'in_server_scope '+startup[source_app]
            body = body.replace(server,
                "$bb printf '%s\\n' 'case4 distinct peer bytes 0123456789' "
                "> /tmp/nginx/html/peer.txt\n"
                "$bb printf '%s\\n' 'case4 whiteout candidate' "
                "> /tmp/nginx/html/deleted.txt\n"+server, 1)
        if app=='peer':
            body=body.replace('/tmp/nginx','/tmp/peer').replace('/output/nginx','/output/peer').replace(':8080',':8081')
            command=command.replace('/output/nginx','/output/peer').replace(':8080',':8081')
        if app=='nginx' and getattr(a,'container_hook',None):
            files['container-hook.sh']=a.container_hook
            body=body.replace('in_server_scope nginx ',
                'in_server_scope /bin/busybox unshare -m -u -i /bin/busybox sh /container-hook.sh nginx ',1)
        if getattr(a,'service_data_disk',None) and source_app=='nginx':
            body=body.replace('/tmp/'+('peer' if app=='peer' else 'nginx')+'/html',
                              '/service-data/'+app)
        phase = f'''echo ready > /output/{app}.warm-ready
while [ ! -e /output/clients-go ]; do $bb sleep 0.05; done
$bb cat /proc/uptime > /output/{app}.client-start
{command} &
client=$!
echo "$client" > /output/{app}.client-pid
set +e
wait "$client"
client_status=$?
set -e
echo "$client_status" > /output/{app}.client-rc
$bb cat /proc/uptime > /output/{app}.client-end
'''
        if ((build_disk and a.switch_diagnostic) or getattr(a,'service_data_disk',None)) and app == 'redis':
            # CSV suppresses Redis's periodic throughput output on both the
            # build-disk and service-data-disk profiles. Waiting for
            # a million-request client can therefore exceed the console-idle
            # allowance even while requests complete. Report SET/GET counters
            # only when they advance; INFO itself never advances these values.
            # This is a diagnostic, not a change to the benchmark or timeout.
            progress = '''(
 previous=
 while [ ! -e /output/redis.client-rc ]; do
  completed=$(redis-cli -h 127.0.0.1 -p 6379 INFO commandstats 2>>/output/redis-progress.stderr |
   $bb awk -F '[:,=]' '/^cmdstat_(set|get):/ { count += $3; seen=1 } END { if (seen) printf "%.0f", count }')
  if [ -n "$completed" ] && [ "$completed" != "$previous" ]; then
   $bb printf 'COMPONENT_CLIENT_PROGRESS redis set_get_calls %s\\n' "$completed" > /dev/console
   $bb printf '%s %s\\n' "$($bb cut -d ' ' -f 1 /proc/uptime)" "$completed" >> /output/redis-progress.tsv
   previous=$completed
  fi
  $bb sleep 5
 done
) &
redis_progress=$!
'''
            phase = phase.replace('set +e\nwait "$client"\n',
                                  progress+'set +e\nwait "$client"\n', 1)
            phase += ('kill "$redis_progress" 2>/dev/null || :\n'
                      'wait "$redis_progress" 2>/dev/null || :\n')
        if getattr(a,'repeat_clients',False):
            again=command.replace('/output/','/output/window-$iteration/')
            phase+='''iteration=1
while [ ! -e /output/service-stop ]; do
 $bb mkdir -p /output/window-$iteration
 '''+again+'''
 echo $? > /output/window-$iteration/'''+app+'''.rc
 iteration=$((iteration+1))
done
'''
        if hold_services:
            phase+='while [ ! -e /output/servers-stop ]; do $bb sleep 0.05; done\n'
        body = body.replace(command+'\n', phase, 1)
        header = f'''set -eu
bb=/bin/busybox
group=/sys/fs/cgroup/case4-{'peer' if peer_services and app=='database' else app}
in_server_scope() {{
 $bb sh -c 'group=$1; shift; echo 0 > "$group/cgroup.procs"; exec "$@"' sh "$group" "$@"
}}
'''
        text = header+body+'\nexit "$client_status"\n'
        subprocess.run(['sh', '-n'], input=text, text=True, check=True)
        path = out/(app+'-midrun.sh')
        path.write_text(text)
        return app, path, command

    with ThreadPoolExecutor(max_workers=3) as workers:
        prepared = list(workers.map(worker, apps))
    files.update({'case4-'+app+'.sh': path for app, path, _ in prepared})
    # Source identities come from the existing cgroup interface; the clients
    # remain outside each server scope, including PostgreSQL's pgbench.
    snapshot = '''set -u
bb=/bin/busybox
phase=$1
$bb cat /proc/uptime >> /output/phase-$phase.uptime
for app in nginx redis database; do
 {
  echo "application $app"
  echo "client_finished $([ -e /output/$app.client-rc ] && echo yes || echo no)"
  if [ -r /output/$app.client-pid ]; then
   client=$($bb cat /output/$app.client-pid)
   echo "client $client"
   $bb cat /proc/$client/stat 2>/dev/null || :
  fi
  for pid in $($bb cat /sys/fs/cgroup/case4-$app/cgroup.procs); do
   echo "server $pid"
   $bb cat /proc/$pid/stat 2>/dev/null || :
   for fd in /proc/$pid/fd/*; do
    echo "fd $pid ${fd##*/} $($bb readlink "$fd" 2>/dev/null)"
   done
  done
 } > /output/$app-$phase.snapshot
done
$bb cat /proc/stat > /output/$phase.stat
# A diagnostic: its exit code is recorded in $phase.integrity-rc and read
# later. Snapshot runs under `set -u` inside a hold that runs under `set -eu`,
# so an unguarded nonzero here aborted the whole live window - job 1675's
# before-withdraw HTTP probe was refused (nginx 155k of ~350k requests,
# pgbench wrote no tps, no `done`). The probe must never drive control flow.
case "$phase" in
 before-publication|published|before-withdraw|midrun|after-withdraw)
  $bb sh /case4-integrity.sh "$phase" || : ;;
esac

# Whiteout observation for the namei version: does a lookup of deleted.txt
# from inside a scope return ENOENT while the same name outside it is visible?
# Run from a child that moves itself into the named cgroup and execs busybox,
# exactly as in_server_scope does for the service starts. This is an
# observation, never a control-flow input: the status goes to whiteout.rc and
# nothing downstream reads it.
if [ "$phase" = midrun ]; then
 for entry in case4-build:/sys/fs/cgroup/case4-build case4-database:/sys/fs/cgroup/case4-database @BUILD_GROUP_ENTRY@; do
  name=${entry%%:*}; group=${entry#*:}
  [ -d "$group" ] || continue
  {
   $bb sh -c 'echo 0 > "$1/cgroup.procs"; shift; exec "$@"' \
     sh "$group" $bb stat -c '%s %n' /tmp/nginx/html/deleted.txt
  } > /output/whiteout-$name.stdout 2> /output/whiteout-$name.stderr
  # Record the stat's own status; `|| :` would leave $? at 0 every time.
  echo "$name $?" >> /output/whiteout.rc
 done
fi
'''
    integrity = '''set -eu
bb=/bin/busybox
phase=$1
(
 $bb wget -q -O /output/$phase.http-body http://127.0.0.1:8080/
 $bb cmp /tmp/nginx/html/index.html /output/$phase.http-body
) > /output/$phase.http-integrity.stdout 2> /output/$phase.http-integrity.stderr &
http=$!
(
 $bb wget -q -O /output/$phase.http-peer-body http://127.0.0.1:8080/peer.txt
 $bb cmp /tmp/nginx/html/peer.txt /output/$phase.http-peer-body
) > /output/$phase.http-peer-integrity.stdout 2> /output/$phase.http-peer-integrity.stderr &
peer=$!
(
 if [ "$phase" = before-publication ]; then
  echo case4-retained-value > /output/redis-integrity.expected
  redis-cli --raw -h 127.0.0.1 -p 6379 SET case4:retained case4-retained-value > /output/redis-integrity.set
  $bb grep -qx OK /output/redis-integrity.set
 fi
 redis-cli --raw -h 127.0.0.1 -p 6379 GET case4:retained > /output/$phase.redis-value
 $bb cmp /output/redis-integrity.expected /output/$phase.redis-value
) > /output/$phase.redis-integrity.stdout 2> /output/$phase.redis-integrity.stderr &
redis=$!
status=0
wait "$http" || status=1
wait "$peer" || status=1
wait "$redis" || status=1
echo "$status" > /output/$phase.integrity-rc
exit "$status"
'''
    hold = '''set -eu
/bin/busybox sh /case4-snapshot.sh published
/bin/busybox sleep 1
/bin/busybox sh /case4-snapshot.sh before-withdraw
'''
    if build_disk:
        # The hold IS the live window on this path (it is appended to the
        # script because a build disk is attached), so the `midrun` snapshot
        # belongs in it. Without it neither the candidate nor its no-package
        # control ever took one: job 1719 published (`publication-return 0`),
        # reached CASE_REALTIME_END, and its 166 exported files hold no
        # `midrun`/`whiteout*`. This is installed here, before the hold files
        # are written at `for name, text in (...)`: a later insertion would
        # land after the write and never reach the guest (probe 1723).
        hold = hold.replace('/bin/busybox sh /case4-snapshot.sh published\n',
            '/bin/busybox sh /case4-snapshot.sh published\n'
            '/bin/busybox sh /case4-snapshot.sh midrun\n', 1)
        hold = hold.replace('/bin/busybox sleep 1',
            'while [ ! -e /output/build-controller.rc ]; do /bin/busybox sleep 0.05; done\n'
            '[ "$(/bin/busybox cat /output/build-controller.rc)" = 0 ]\n'
            '[ "$(/bin/busybox cat /output/build.done)" = 0 ]\n'
            'for app in nginx redis database; do\n'
            ' while [ ! -e /output/$app.client-rc ]; do /bin/busybox sleep 0.05; done\n'
            'done')
    if a.request_package:
        from experiments.perf.attribution.applications import runtime_dependencies
        from tools.toolchain import HOME
        supplied=json.loads((a.request_package/'request-files.json').read_text())
        files.update({name:Path(path) for name,path in supplied.items()})
        files['usr/local/lib/libcomponent.so']=HOME/'llvm-bpf/bin/libcomponent.so'
        files['usr/lib/x86_64-linux-gnu/liburing-ffi.so.2']=Path('/usr/lib/x86_64-linux-gnu/liburing-ffi.so.2')
        files.update(runtime_dependencies({k:v for k,v in files.items() if k.endswith('.so') or '.so.' in k},()))
        request = '''/bin/busybox mkdir -p /tmp/request/lower /tmp/request/upper /tmp/request/work /tmp/request/merged
/bin/busybox printf '%s\\n' request-correctness > /tmp/request/lower/shared
/bin/busybox mount -t overlay overlay -o lowerdir=/tmp/request/lower,upperdir=/tmp/request/upper,workdir=/tmp/request/work /tmp/request/merged
set +e
/usr/bin/python3.12 /request-choices.py > /output/request-choices.stdout 2> /output/request-choices.stderr
request_status=$?
set -e
echo "$request_status" > /output/request-choices.rc
[ "$request_status" -eq 0 ]
'''
        hold=hold.replace('/bin/busybox sleep 1',request+'/bin/busybox sleep 1')
    if a.jit_witness:
        if a.jit_subprograms:
            files['host-contention.py']=ROOT/'runtime/measure/host_contention.py'
            program=a.witness_program or a.witness_function
            query='''/usr/bin/python3.12 /host-contention.py --guest-jit-details --program-id "$(/bin/busybox awk -F '\t' -v target=@FUNCTION@ '$1 == "jit" && $2 == target { print $3; exit }' /output/publication.stdout)" > /output/jit-subprograms.json
'''.replace('@FUNCTION@',shlex.quote(program))
            if a.witness_type_id is not None:
                query=query.replace(' > /output/jit-subprograms.json',
                    ' --function-type-id '+str(a.witness_type_id)+' --jit-name '+shlex.quote(a.witness_function)+
                    ' --output /output/jit-subprograms.json > /output/subprogram-jit.tsv')
            hold=hold.replace('set -eu\n','set -eu\n'+query,1)
        begin=JIT_BEGIN.replace(
            '@WITNESS_FUNCTION@',shlex.quote(a.witness_function)).replace(
            '/output/database.txt','/output/subprogram-jit.tsv' if a.witness_type_id is not None else '/output/publication.stdout').replace(
            'USECASE_JIT_BEGIN 0 database ', 'USECASE_JIT_BEGIN 0 '+a.switch_application+' ')
        # A subprogram address is obtained from the actual loaded program
        # before the serial handshake arms that address.
        if a.witness_type_id is not None:hold=hold.replace(query,query+begin,1)+JIT_END
        else:hold=hold.replace('set -eu\n','set -eu\n'+begin,1)+JIT_END
        if build_disk:
            # The entry window is the full build, not the subsequent silent
            # Redis completion wait. Close it while the guest is alive even
            # if a later service fails; keep that service failure separately.
            build_done = '[ "$(/bin/busybox cat /output/build.done)" = 0 ]\n'
            hold = hold.removesuffix(JIT_END).replace(build_done,build_done+JIT_END,1)
    if build_disk and a.switch_diagnostic:
        hold = hold.replace('while [ ! -e /output/build-controller.rc ];',
            'echo COMPONENT_PHASE wait-build > /dev/console\n'
            'while [ ! -e /output/build-controller.rc ];',1)
        hold = hold.replace('for app in nginx redis database; do\n',
            'echo COMPONENT_PHASE build-complete > /dev/console\n'
            'for app in nginx redis database; do\n'
            ' echo COMPONENT_PHASE wait-client "$app" > /dev/console\n',1)
        hold = hold.replace('/bin/busybox sh /case4-snapshot.sh before-withdraw\n',
            'echo COMPONENT_PHASE clients-complete > /dev/console\n'
            '/bin/busybox sh /case4-snapshot.sh before-withdraw\n',1)
    # With a build disk and a package the build runs inside the published
    # group (see the build_disk block below), so the midrun whiteout
    # observation has to name that path too.
    if build_disk and (a.switch_package or requested_build_path is not None):
        snapshot = snapshot.replace('@BUILD_GROUP_ENTRY@',
            'case4-build-path:'+build_path)
    else:
        snapshot = snapshot.replace('@BUILD_GROUP_ENTRY@', '')
    for name, text in [('case4-snapshot.sh', snapshot), ('case4-hold.sh', hold),
                       ('case4-integrity.sh', integrity)]:
        path = out/name
        path.write_text(text)
        subprocess.run(['sh', '-n', path], check=True)
        files[name] = path
    if peer_services:
        integrity=integrity[:integrity.index('(\n if [ "$phase" = before-publication ]')]+integrity[integrity.index('status=0\n'):]
        integrity=integrity.replace('wait "$redis" || status=1\n','').replace('http://127.0.0.1:8080/peer.txt','http://127.0.0.1:8081/peer.txt').replace('/tmp/nginx/html/peer.txt','/tmp/peer/html/peer.txt')
        (out/'case4-integrity.sh').write_text(integrity)
    package = a.switch_package
    probe = bool(package and a.switch_probe_file)
    probe_load = probe_start = probe_withdraw = ''
    if probe:
        from runtime.native.native_build import observer_module
        from tools import toolchain
        files['handle_binding_fixture.ko'] = a.switch_observer or observer_module(
            a.tree/'build', a.tree/'kernel', a.tree/'runtime-observer',
            pahole=ROOT/'scripts/pahole-globals.sh', fixture=ROOT/'runtime/tests/handle_binding_fixture.c')
        files['file-choice-probe'] = toolchain.HOME/'llvm-bpf/bin/file-choice-probe'
        probe_load = '/bin/busybox insmod /handle_binding_fixture.ko\n'
        probe_command = (f'echo 0 > /sys/fs/cgroup/case4-{a.switch_application}/cgroup.procs; '
                         f'exec /file-choice-probe {shlex.quote(a.switch_probe_file)} /output/file-choices')
        peer_prepare = ''
        if a.switch_probe_peer_file:
            peer = shlex.quote(a.switch_probe_peer_file)
            peer_prepare = f"$bb printf '%s\\n' 'case4-independent-filesystem-value' > {peer}\n"
            probe_command += ' '+peer
            if a.switch_probe_peer_same_filesystem:
                probe_command += ' same-filesystem'
        probe_start = peer_prepare+(f'$bb sh -c {shlex.quote(probe_command)} '
                       '> /output/file-choices.stdout 2> /dev/console &\n'
                       'probe=$!\nfor attempt in $($bb seq 1 6000); do\n'
                       ' [ ! -e /output/file-choices.ready ] || break\n $bb sleep 0.01\ndone\n'
                       '[ -e /output/file-choices.ready ]\n')
        hold = hold.replace('/bin/busybox sleep 1',
            '/bin/busybox touch /output/file-choices.published\n'
            'for attempt in $(/bin/busybox seq 1 6000); do\n'
            ' [ ! -e /output/file-choices.observed ] || break\n /bin/busybox sleep 0.01\ndone\n'
            '[ -e /output/file-choices.observed ]\n'
            '/bin/busybox sleep 1')
        (out/'case4-hold.sh').write_text(hold)
        probe_withdraw = ('$bb touch /output/file-choices.withdrawn\nwait "$probe"\n'
                          'echo 0 > /output/file-choices.rc\n')
    if package:
        supplied = json.loads((package/'files.json').read_text())
        files.update({'switch/'+name: Path(source).resolve() for name, source in supplied.items()})
        files['usr/local/bin/image-link'] = current_loader(out)
        process_scope = ''
        if a.switch_process_tree:
            root_file = {'nginx': '/tmp/nginx/nginx.pid', 'redis': '/tmp/redis/pid',
                         'database': '/tmp/pg/data/postmaster.pid'}[a.switch_application]
            process_scope = f'--process-tree "$(/bin/busybox head -n 1 {root_file})" '
        object_scope = '--objects ' if a.switch_objects else ''
        task_scope = '' if a.switch_global else f'--cgroup /sys/fs/cgroup/case4-{a.switch_application} '
        publication = (f'/usr/local/bin/image-link --result /output/publication.json --jit-metadata '+verified_option+
                       task_scope+process_scope+object_scope+
                       '/switch/image.tsv -- /bin/busybox sh /case4-hold.sh '
                       '> /output/publication.stdout 2> /output/publication.stderr')
    else:
        publication = '/bin/busybox sh /case4-snapshot.sh midrun'
        if build_disk:
            publication = '/bin/busybox sh /case4-hold.sh'
    if getattr(a,'workload_controller',None):
        files['workload-controller.sh']=a.workload_controller
        publication='/bin/busybox sh /workload-controller.sh '+shlex.quote(a.workload_argument or '')
    hold_inside_loader = False
    if getattr(a,'scope_from_start',False):
        # `--switch-global` moves the client release (CASE_REALTIME_START,
        # clients-go, the clients-started snapshot) and the JIT arming into
        # case4-hold.sh. Running the hold is therefore required whenever that
        # move happened, not only for a build disk: without it the clients are
        # never released, no clients-started snapshot exists, and the overlap
        # check rejects the window (mballoc 1608/1613/1657). (USECASE,
        # 2026-11-25, coordinator-named runner defect 1 and 2.)
        #
        # The midrun snapshot cannot be taken before the release either: with
        # the release moved into the hold, a snapshot taken first sees no
        # client at all (every `client <pid>` line absent, all three clients
        # inactive) and the overlap check rejects the window even though the
        # hold works. Job 1670's policy arm measured exactly this - midrun at
        # uptime 72.87 s, clients-started at 73.11 s, i.e. midrun 0.24 s
        # BEFORE the release. So it moves into the hold, right after
        # clients-started (see the `hold =` line below). (USECASE, 2026-11-25,
        # runner defect 4.)
        # When a package is published, image-link already runs
        # `sh /case4-hold.sh` as its published child (the `publication=`
        # above), so the hold must NOT be appended a second time: doing that
        # ran the whole live window twice (probe-r4-defect4: the hold line
        # appears both inside the image-link command and on its own).
        # (USECASE, 2026-11-25, runner defect 5.)
        # The startup wrapper below already owns scoped publication. Its
        # build child runs the hold directly, never a second loader writing
        # the same publication files. Global switching keeps its inner load.
        if package and not a.switch_global and not getattr(a,'workload_controller',None):
            publication = '/bin/busybox sh /case4-hold.sh'
        hold_inside_loader = bool(package) and a.switch_global and not getattr(a,'workload_controller',None)
        if build_disk or (a.switch_global and package):
            if not hold_inside_loader and publication != '/bin/busybox sh /case4-hold.sh':
                publication+='\n/bin/busybox sh /case4-hold.sh'
        else:
            publication='/bin/busybox sh /case4-snapshot.sh midrun'
    if getattr(a,'workload_files',None):
        files.update({name:Path(path) for name,path in json.loads(a.workload_files.read_text()).items()})
    if a.preload_switch and package:
        files['request-choices.py']=Path(__file__).with_name('request_choices.py')
        source='/sys/fs/cgroup/case4-'+a.switch_application
        destination='/sys/fs/cgroup/case4-live'
        publication=('(\nset -e\n/usr/bin/python3.12 /request-choices.py --move-group '+source+' '+destination+
            ' --out /output/binding-enter.json\n/bin/busybox sh /case4-hold.sh\n'+
            '/usr/bin/python3.12 /request-choices.py --move-group '+destination+' '+source+
            ' --out /output/binding-leave.json\n)')
    script = SETUP+probe_load+'''
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
for app in nginx redis database; do
 $bb mkdir -p /sys/fs/cgroup/case4-$app
 $bb sh /case4-$app.sh > /output/$app.worker.stdout 2> /output/$app.worker.stderr &
 echo $! > /output/$app.worker-pid
done
ready=0
for attempt in $($bb seq 1 6000); do
 ready=1
 for app in nginx redis database; do
  [ -e /output/$app.warm-ready ] || ready=0
 done
 [ "$ready" -eq 0 ] || break
 $bb sleep 0.05
done
[ "$ready" -eq 1 ] || exit 124
'''+probe_start+'''echo CASE_REALTIME_START > /dev/console
echo go > /output/clients-go
for app in nginx redis database; do
 for attempt in $($bb seq 1 100); do
  [ ! -e /output/$app.client-pid ] || break
  $bb sleep 0.01
 done
done
$bb sh /case4-snapshot.sh clients-started
$bb sleep 1
$bb sh /case4-snapshot.sh before-publication
set +e
'''+publication+'''
publication_status=$?
set -e
echo "$publication_status" > /output/publication.rc
'''+probe_withdraw+'''$bb sh /case4-snapshot.sh after-withdraw
status=$publication_status
for app in nginx redis database; do
 worker=$($bb cat /output/$app.worker-pid)
 set +e
 wait "$worker"
 worker_status=$?
 set -e
 echo "$worker_status" > /output/$app.worker-rc
 [ "$worker_status" -eq 0 ] || status=$worker_status
done
$bb sh /case4-snapshot.sh clients-finished
echo CASE_REALTIME_END > /dev/console
echo done > /output/done
dmesg > /output/dmesg
exit "$status"
'''
    if build_disk:
        # The build runs in a cgroup nested INSIDE the group the version is
        # published into, so a scoped rule binds the build too. Before this the
        # build entered the sibling `case4-build` while a run published into
        # `case4-database` (or into `case4-build` itself): the rule keys on the
        # cgroup inode (rt_cgroup_rule_program) and matches with
        # cgroup_is_descendant, so a sibling is outside the scope and the
        # candidate never ran - cohorts A/B and the first VERIFY set measured
        # the same kernel twice, the candidate's `run_cnt` 0 (VERIFY,
        # 2026-11-26). Nesting also keeps the loader's own child out of the
        # build's group: the deadlock that stalled run-w2-norecvmsg-five.sh was
        # that child (it releases clients-go) and the build controller waiting
        # for the same file inside one group.
        # A package run publishes into `case4-<application>`, so its build
        # goes one level deeper; a control run keeps the build's own group.
        # New paired cohorts can give both variants the exact same path;
        # keep existing cohort commands unchanged when it is unspecified.
        script = script.replace(SETUP, SETUP+DISK_SETUP, 1)
        script = script.replace('echo CASE_REALTIME_START > /dev/console',
            '$bb mkdir -p '+shlex.quote(build_path)+'\n(\n echo 0 > '+shlex.quote(build_path+'/cgroup.procs')+'''
 while [ ! -e /output/clients-go ]; do $bb sleep 0.01; done
 $bb cat /proc/uptime > /output/build-start.uptime
 set +e
 /usr/bin/python3.12 /compile-workload.py --guest --workload @BUILD_WORKLOAD@ @BUILD_LEASE@ > /output/build-controller.stdout 2> /output/build-controller.stderr
 build_status=$?
 set -e
 echo "$build_status" > /output/build-controller.rc
 $bb cat /proc/uptime > /output/build-end.uptime
 exit "$build_status"
) &
build_pid=$!
echo CASE_REALTIME_START > /dev/console'''.replace('@BUILD_WORKLOAD@',a.build_workload).replace(
 '@BUILD_LEASE@', f'--lease-ms {a.build_lease_ms}' if getattr(a,'build_lease_ms',None) else ''), 1)
        script = script.replace('echo CASE_REALTIME_END > /dev/console',
            'wait "$build_pid"\n'+ 'echo CASE_REALTIME_END > /dev/console', 1)
        if a.profile_kernel:
            build_command='/usr/bin/python3.12 /compile-workload.py --guest --workload '
            script=script.replace(build_command,
                '$bb cat /proc/kallsyms > /output/profile-kallsyms\n'
                +(('$bb stat -c %i '+shlex.quote(build_path)+' > /output/profile-build-cgroup-id\n')if getattr(a,'profile_task_context',False)else '')+
                ' echo USECASE_PROFILE_BUILD_START > /dev/console\n '+build_command,1)
            script=script.replace('$bb cat /proc/uptime > /output/build-end.uptime',
                'echo USECASE_PROFILE_BUILD_END > /dev/console\n'
                ' $bb cat /proc/uptime > /output/build-end.uptime',1)
        if a.jit_witness and a.scope_from_start and package and not a.switch_global:
            # Startup publication already supplied the actual JIT address.
            # Arm before releasing the build, so a completed no-hit witness
            # includes its opening calls as well as its later work. Timed
            # arms never enter this observer-only branch.
            hold_path = out/'case4-hold.sh'
            observed_hold = hold_path.read_text().replace(begin, '', 1)
            observer_begin = begin
            if a.jit_subprograms:
                observed_hold = observed_hold.replace(query, '', 1)
                observer_begin = query + observer_begin
            hold_path.write_text(observed_hold)
            script = script.replace('echo go > /output/clients-go\n',
                                    observer_begin+'echo go > /output/clients-go\n', 1)
    if hold_services:
        script=script.replace('status=$publication_status\n',
            '$bb touch /output/servers-stop\nstatus=$publication_status\n',1)
    if getattr(a,'workload_setup',None):
        files['workload-setup.sh']=a.workload_setup
        script=script.replace('[ "$ready" -eq 1 ] || exit 124\n',
            '[ "$ready" -eq 1 ] || exit 124\n$bb sh /workload-setup.sh\n',1)
    if getattr(a,'repeat_clients',False):
        script=script.replace('status=$publication_status\n',
            '$bb touch /output/service-stop\nstatus=$publication_status\n',1)
    if peer_services:
        for path in (out/'case4-snapshot.sh',out/'case4-hold.sh'):
            path.write_text(path.read_text().replace('nginx redis database','nginx peer database'))
        script=script.replace('nginx redis database','nginx peer database')
    if getattr(a,'service_data_disk',None):
        script=script.replace(SETUP,SETUP+'\n/bin/busybox mkdir -p /service-data\n'
            '/bin/busybox mount -t ext4 /dev/vda /service-data\n'
            '/bin/busybox mkdir -p /service-data/nginx /service-data/peer /tmp/nginx /tmp/peer\n'
            '/bin/busybox ln -s /service-data/nginx /tmp/nginx/html\n'
            '/bin/busybox ln -s /service-data/peer /tmp/peer/html\n',1)
    if a.operations_trace:
        script = script.replace('set +e\n'+publication,
            operations_update_trace(a.tree, a.image)+'set +e\n'+publication, 1)
    if a.switch_global and package:
        # Servers have already started and warmed up on the image version.
        # Cold package loading can take longer than a timed client window:
        # release the clients and compilation only from the live version's
        # child, then keep the same servers until after withdrawal.
        begin = script.index('echo CASE_REALTIME_START > /dev/console\n')
        end = script.index('$bb sh /case4-snapshot.sh clients-started\n', begin)
        end += len('$bb sh /case4-snapshot.sh clients-started\n')
        # `midrun` belongs after the release, not before it: the release moved
        # into this block, so a snapshot taken first sees no client at all
        # (job 1670: midrun at uptime 72.87 s, clients-started at 73.11 s).
        clients = (script[begin:end]
                   +'$bb sh /case4-snapshot.sh midrun\n')
        script = script[:begin]+script[end:]
        # If loading/publication fails before its child runs, the same
        # workers still need to finish so PID1 can export the failure. Their
        # subsequent image-version work is not a published-version result.
        script = script.replace('echo "$publication_status" > /output/publication.rc\n',
            'echo "$publication_status" > /output/publication.rc\necho go > /output/clients-go\n', 1)
        hold = hold.replace('set -eu\n', 'set -eu\nbb=/bin/busybox\n'+clients, 1)
        if getattr(a,'capture_loader',False):
            from experiments.perf.attribution.applications import loader_capture_files,loader_capture_command
            files.update(loader_capture_files(a.tree,package,out))
            files['measure-observations.py']=ROOT/'runtime/measure/host_contention.py'
            def capture(moment):
                command=loader_capture_command(package.parent.name,a.image,a.run,moment,
                    '/output/publication.json').rstrip('\n')
                return ('( set +e\n'+command+'\nstatus=$?\necho "$status" > /output/capture-'+moment+'.rc\n)\n')
            script=script.replace(publication,capture('before')+publication,1)
            script=script.replace('publication_status=$?\n','publication_status=$?\n'+capture('rollback'),1)
            hold=hold.replace('set -eu\n','set -eu\n'+capture('live'),1)
        if hold_inside_loader:
            # This hold runs as image-link's published child (bound in the
            # `--scope-from-start` block above), so it is the live window of a
            # package arm; the `midrun` snapshot has to be inside it. The
            # build-disk path got the same line where its hold is built.
            hold = hold.replace('/bin/busybox sh /case4-snapshot.sh published\n',
                '/bin/busybox sh /case4-snapshot.sh published\n'
                '/bin/busybox sh /case4-snapshot.sh midrun\n', 1)
        (out/'case4-hold.sh').write_text(hold)
        subprocess.run(['sh', '-n', out/'case4-hold.sh'], check=True)
    if a.switch_diagnostic:
        # Observe the existing loader without changing its load arguments.
        # Preserve its separate files as well as a serial copy, including
        # when a failure prevents the normal final guest export.
        names = ('controller.stderr', 'publication.stdout', 'publication.stderr',
                 'nginx.worker.stderr', 'redis.worker.stderr', 'database.worker.stderr')
        paths = ' '.join('/output/'+name for name in names)
        observations = ''
        if build_disk:
            # Follow lifecycle files without creating them: hold uses their
            # existence to distinguish pending work from completed commands.
            observed = ('build-controller.stdout', 'build-controller.stderr',
                        'build-controller.rc', 'build.done', 'build-metrics.json',
                        'nginx.txt', 'redis.csv', 'database.txt', 'database.stderr')
            observed += tuple(app+'.'+suffix for app in ('nginx','redis','database')
                              for suffix in ('client-rc','worker-rc'))
            observations = ' '+' '.join('/output/'+name for name in observed)
        script = ('/bin/busybox dmesg -n 8\n/bin/busybox touch '+paths+'\n'
                  '/bin/busybox tail -n +1 -F '+paths+observations+' > /dev/console &\n'
                  'diagnostic_tail=$!\necho COMPONENT_PHASE setup > /dev/console\n'+script)
        if build_disk:
            script = script.replace(DISK_SETUP, 'echo COMPONENT_PHASE data-mount > /dev/console\n'+
                DISK_SETUP+'echo COMPONENT_PHASE data-ready > /dev/console\n', 1)
        script = script.replace('[ "$ready" -eq 1 ] || exit 124',
            'echo COMPONENT_PHASE warm-ready "$ready" > /dev/console\n[ "$ready" -eq 1 ] || exit 124', 1)
        script = script.replace('set +e\n'+publication,
            'echo COMPONENT_PHASE before-publication > /dev/console\nset +e\n'+publication, 1)
        script = script.replace('publication_status=$?\n',
            'publication_status=$?\necho COMPONENT_PHASE publication-return "$publication_status" > /dev/console\n', 1)
        script = script.replace('exit "$status"\n', 'kill "$diagnostic_tail"\nexit "$status"\n', 1)
    if a.preload_switch and package:
        child=out/'preloaded-controller.sh'
        controller=script.removeprefix(SETUP).replace('$bb mount -t cgroup2 none /sys/fs/cgroup\n','',1)
        child.write_text('exec 2>>/output/controller.stderr\nset -e\n'
            'echo 0 > /sys/fs/cgroup/case4-controller/cgroup.procs\n'+controller)
        files[child.name]=child
        script=SETUP+'''bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/case4-controller /sys/fs/cgroup/case4-live
set +e
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/case4-live /switch/image.tsv -- /bin/busybox sh /preloaded-controller.sh > /output/publication.stdout 2> /output/publication.stderr
status=$?
echo "$status" > /output/publication.rc
exit "$status"
'''
    if getattr(a,'scope_from_start',False) and package:
        child=out/'scoped-services.sh'
        child.write_text('echo 0 > /sys/fs/cgroup/case4-controller/cgroup.procs\n'+
            script.removeprefix(SETUP).replace('$bb mount -t cgroup2 none /sys/fs/cgroup\n','',1))
        files[child.name]=child
        script=SETUP+'''bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/case4-controller /sys/fs/cgroup/case4-@APPLICATION@
$bb touch /output/publication.stdout /output/publication.stderr
$bb tail -n +1 -F /output/publication.stdout /output/publication.stderr > /dev/console &
publisher_tail=$!
set +e
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/case4-@APPLICATION@ /switch/image.tsv -- /bin/busybox sh /scoped-services.sh > /output/publication.stdout 2> /output/publication.stderr
status=$?
kill "$publisher_tail"
echo "$status" > /output/publication.rc
exit "$status"
'''.replace('@APPLICATION@',a.switch_application)
    if verified_option:
        # The outer startup/preloaded forms use their own loader command.
        script=script.replace('--jit-metadata --cgroup', '--jit-metadata '+verified_option+'--cgroup')
    script = with_map_create_version(a, out, files, script)
    path = out/'launch.sh'
    path.write_text(script)
    subprocess.run(['sh', '-n', path], check=True)
    manifest = dict(workloads={app: command for app, _, command in prepared},
                    workload_parameters=('existing 5-second warmups and30-second wrk/pgbench; trusted peer nginx/PostgreSQL' if peer_services else
                        'existing 5-second warmups, 30-second wrk/pgbench, one million requests per Redis SET/GET test'),
                    publication=('server scope held before workload startup' if getattr(a,'scope_from_start',False) else
                                 'global view via existing image-link' if a.switch_global else
                                 'prepared task binding activated mid-run by cgroup membership' if a.preload_switch else
                                 'object creation within server scope via existing image-link' if a.switch_objects else
                                 'server process tree within its cgroup via existing image-link' if a.switch_process_tree else
                                 'server cgroup via existing image-link') if package else 'none; concurrent control',
                    package=str(package) if package else None,
                    load_verified_tiers=bool(verified_option),
                    diagnostic=a.switch_diagnostic,
                    loader_capture=bool(getattr(a,'capture_loader',False)),
                    preloaded=a.preload_switch,
                    activation=('scope publication before server creation' if getattr(a,'scope_from_start',False) else
                                'same warmed servers; timed clients and compilation start after global publication' if a.switch_global else
                                'mid-run cgroup membership; rule installed before service warmups' if a.preload_switch else 'image-link publication'),
                    scope_limit=('Finite observer snapshots and byte checks establish coexistence for the observed file handles; '
                                 'matching object creation within the server scope also selects same-filesystem peers. '
                                 'Application request-boundary selection remains unmeasured' if probe else
                                 'Global publication and application completion are observed; per-task compositions are unmeasured' if a.switch_global else
                                 'Server scopes and application completion are observed; file/request choices are unmeasured'),
                    integrity=('standard application errors, both HTTP server response bytes and pg_amcheck; not every benchmark response is byte-validated' if peer_services else
                        'standard application errors, sampled HTTP response bytes and a retained Redis value across phases, plus pg_amcheck; not every benchmark response is byte-validated'))
    manifest_path = out/'switch-workload.json'
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n')
    files['case4-workload.json'] = manifest_path
    if not execute:
        record_inputs(a.tree, out/'preparation', [0, 1, 2, 3], extra=(Path(__file__), path, *files.values()))
        print(json.dumps(dict(prepared=str(out), syntax='passed', execution='pending', **manifest)))
        return dict(files=files,script=script,manifest=manifest,out=out)
    # Reuse the existing ordinary host-contention recorder and CPU-pinning
    # path. Neither host tracing nor instruction-pointer sampling is enabled.
    from experiments.perf.realtime.run import execute as execute_guest
    def boot(extra=(),callback=None):
        execute_guest(a.tree, out, a.image,
                  dict(host_cpus=[0, 1, 2, 3], threads=4, guest_memory_mib=getattr(a,'guest_memory_mib',2048),
                       extra_qemu_args=tuple(disk_args(build_disk) if build_disk else ())+
                           tuple(['-drive','if=virtio,format=raw,snapshot=on,file='+str(a.service_data_disk)] if getattr(a,'service_data_disk',None) else ())+
                           tuple(extra)),
                  30, files, script, timeout_seconds=600,serial_observer=callback)
    if a.profile_kernel and build_disk:
        profile_application(out,a.duration,boot,a.tree/'inputs'/(a.image+'.vmlinux'),roles=('BUILD',),
                            task_context=getattr(a,'profile_task_context',False))
    elif a.jit_witness:
        # The compilation controller execs make; "build" names its cgroup,
        # not a Linux task comm that the untimed observer can match.
        comm={'database':'postgres','build':'make'}.get(a.switch_application,a.switch_application)
        observed_jit_boot(a.tree,a.image,out,boot,comm,
                          inject_debug_list_fault if a.debug_list_fault else None)
    else:boot()
    return summarize_switch_workload(a)


def summarize_switch_workload(a):
    from experiments.perf.attribution.applications import parse
    out=a.tree/'raw/usecase-applications'/a.run
    apps=('nginx','peer','database') if getattr(a,'peer_services',False) else ('nginx','redis','database')
    package=a.switch_package
    probe=bool(package and a.switch_probe_file)
    build_disk=a.build_data_disk
    manifest=json.loads((out/'switch-workload.json').read_text())
    raw = out/'run'
    publication_status = read(raw, 'publication.rc').strip()
    if publication_status != '0':
        raise ValueError('publication controller failed with status '+publication_status+'; raw retained')
    metrics = parse(raw, apps, 'postgres')
    if build_disk:
        build = json.loads(read(raw, 'build-metrics.json'))
        (out/'build-metrics.json').write_text(json.dumps(build,indent=2)+'\n')
        if build['returncode'] != 0 or build['elf_returncode'] != 0:
            raise ValueError('concurrent application compilation failed; raw retained')
        # A lease arm that never had its lease accepted measured nothing: the
        # loaded version's setter is the only thing that can accept command
        # 82, so its verdict is the witness that the version was in force.
        if getattr(a, 'build_lease_ms', None) and 'lease_result' in build:
            accepted = bool((build['lease_result'] or {}).get('accepted'))
            (out/'lease-verdict.json').write_text(json.dumps(
                dict(build_lease_ms=a.build_lease_ms,
                     verdict=build['lease_result'],
                     version_in_force_for_this_arm=accepted), indent=2)+'\n')
    if probe and read(raw, 'file-choices.rc').strip() != '0':
        raise ValueError('file choice probe failed; raw retained')
    if read(raw, 'database-integrity.rc').strip() != '0':
        raise ValueError('pg_amcheck failed; raw retained')
    if a.request_package and read(raw, 'request-choices.rc').strip() != '0':
        raise ValueError('request choice witness failed; raw retained')
    for app in apps:
        if read(raw, app+'.worker-rc').strip() != '0':
            raise ValueError(app+' worker failed; raw retained')
    receipt = json.loads(read(raw, 'publication.json')) if package else None
    # A publication act is a linked entry, a linked operation table, or a
    # loaded program with no binding at all: a table-only component (one
    # function, zero operations) publishes by loading its body and binding
    # nothing, and its receipt honestly reports linked_entries 0. Requiring
    # entries > 0 rejected five valid arms of job 1647 (verified 1, trusted 0,
    # linked 0/restored 0). (USECASE, 2026-11-25.)
    published_units = ((receipt or {}).get('linked_entries', 0) +
                       (receipt or {}).get('linked_operations', 0) +
                       sum(((receipt or {}).get('loaded_programs') or {}).values()))
    if receipt and not (receipt.get('publication_attempted') and receipt.get('returncode') == 0 and
                        published_units > 0 and
                        receipt.get('linked_entries') == receipt.get('restored_entries') and
                        receipt.get('linked_operations', 0) == receipt.get('restored_operations', 0)):
        raise ValueError('publication or withdrawal incomplete; raw retained')
    phases = ('clients-started','midrun','after-withdraw') if getattr(a,'scope_from_start',False) else ('before-publication', 'published', 'before-withdraw', 'after-withdraw') if package else (
        ('clients-started','published','before-withdraw','after-withdraw') if build_disk else
        ('clients-started', 'midrun', 'after-withdraw'))
    active = {}
    missing_snapshots = []
    for phase in phases:
        active[phase] = {}
        for app in apps:
            name = app+'-'+phase+'.snapshot'
            if not (raw/(name+'.gz')).is_file():
                active[phase][app] = None
                missing_snapshots.append(name)
                continue
            snapshot = read(raw, name)
            client = next((line.split()[1] for line in snapshot.splitlines()
                           if line.startswith('client ')), '')
            stat = next((line for line in snapshot.splitlines() if line.startswith(client+' (')), '')
            active[phase][app] = ('client_finished no' in snapshot and bool(stat) and
                                 stat.rsplit(') ', 1)[1].split()[0] != 'Z')
    observations = dict(active_clients=active, missing_client_snapshots=missing_snapshots, publication=receipt,
                        scope=manifest['scope_limit'])
    from tools.kvm_guest import packed
    packed(out/'switch-observations.json.gz',json.dumps(observations,indent=2).encode())
    if package and not (build_disk or getattr(a,'service_data_disk',None)) and not all(value for row in active.values() for value in row.values()):
        raise ValueError('publication did not overlap all continuing clients; raw retained')
    packed(out/'switch-metrics.json.gz',json.dumps(dict(metrics=metrics,publication=receipt,
        scope=manifest['scope_limit'],timing='concurrent workload window; pairing is recorded separately'),indent=2).encode())
    print(json.dumps(dict(raw=str(raw),application_metrics=metrics,
        publication={k:v for k,v in receipt.items()if k!='functions'} if receipt else None)))


def switch_pairs(a):
    """Alternate image/upstream versions of the existing compilation/services run."""
    original=list(sys.argv[1:]);base=[];index=0
    while index<len(original):
        word=original[index]
        if word in ('--switch-pairs','--run','--switch-package'):
            index+=2;continue
        if word=='--dry-run':index+=1;continue
        base.append(word);index+=1
    plans=[]
    for cycle in range(a.switch_pairs):
        variants=('image','upstream')if cycle%2==0 else('upstream','image')
        for variant in variants:
            run=a.run+f'/pair-{cycle:02d}-{variant}'
            command=[sys.executable,str(Path(__file__).resolve()),*base,'--run',run]
            if variant=='upstream':command+=['--switch-package',str(a.switch_package)]
            plans.append(dict(cycle=cycle,variant=variant,run=run,command=command))
    if a.dry_run:
        print(json.dumps(dict(image=a.image,pairs=a.switch_pairs,arms=plans,
            image_build=False,workload='unchanged compilation plus nginx/Redis/PostgreSQL')))
        return
    out=a.tree/'raw/usecase-applications'/a.run
    out.mkdir(parents=True,exist_ok=True)
    (out/'plan.json').write_text(json.dumps(plans,indent=2)+'\n')
    rows=[]
    for plan in plans:
        log=out/f"pair-{plan['cycle']:02d}-{plan['variant']}.worker.log"
        with log.open('a')as stream:
            rc=subprocess.run(plan['command'],stdout=stream,stderr=subprocess.STDOUT).returncode
        raw=a.tree/'raw/usecase-applications'/plan['run']
        row=dict(image=a.image,cycle=plan['cycle'],variant=plan['variant'],returncode=rc,raw=str(raw))
        if rc==0:
            metrics=json.loads(read(raw,'switch-metrics.json'))
            receipt=metrics['publication']
            for key,value in metrics['metrics'].items():row[key]=value['value']
            build=json.loads((raw/'build-metrics.json').read_text())
            row.update(build_seconds=build['wall_ns']/1e9,build_rc=build['returncode'],elf_rc=build['elf_returncode'],
                pg_amcheck_rc=int(read(raw/'run','database-integrity.rc').strip()))
            for phase in ('before-publication','published','before-withdraw','after-withdraw'):
                row[phase+'_byte_rc']=int(read(raw/'run',phase+'.integrity-rc').strip())
            if receipt:
                row.update({k:receipt[k]for k in ('linked_entries','restored_entries','linked_operations',
                    'restored_operations','publication_error','restoration_error','pipeline_bugs')})
                row['execution_tiers']=json.dumps(receipt.get('loaded_programs',{}),sort_keys=True)
            context=json.loads((raw/'contention.json').read_text())
            row.update(host_load1_max=context.get('host_load1_max'),
                host_vcpu_runqueue_wait_ms=context.get('host_vcpu_runqueue_wait_ms'))
        rows.append(row)
        fields=list(dict.fromkeys(key for r in rows for key in r))
        with (out/'windows.csv').open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
        print(json.dumps(row),flush=True)
    pairs=[]
    for cycle in range(a.switch_pairs):
        arms={r['variant']:r for r in rows if r['cycle']==cycle}
        image,upstream=arms['image'],arms['upstream']
        row=dict(image=a.image,cycle=cycle,image_returncode=image['returncode'],upstream_returncode=upstream['returncode'])
        for key in ('build_seconds','nginx.requests','nginx.p99','redis.set','redis.set.p99',
                    'redis.get','redis.get.p99','postgres.transactions','postgres.p99'):
            row[key+'_upstream_over_image']=(upstream[key]/image[key]
                if image.get(key)and upstream.get(key)is not None else None)
        pairs.append(row)
    with (out/'pairs.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(pairs[0]));writer.writeheader();writer.writerows(pairs)
    # Retain every planned arm and both tables before propagating child failure.
    # A successful summary write does not make a failed guest successful.
    if any(row['returncode'] != 0 for row in rows):
        raise SystemExit(1)


def file_switch_workload(a, execute=False):
    """File-only lifetime diagnostic using the existing probe and loader."""
    from tools import toolchain
    out = a.tree/'raw/usecase-applications'/a.run
    out.mkdir(parents=True, exist_ok=True)
    supplied = json.loads((a.switch_package/'files.json').read_text())
    files = {'switch/'+name: Path(source).resolve() for name, source in supplied.items()}
    files.update({'usr/local/bin/image-link': current_loader(out),
                  'file-choice-probe': toolchain.HOME/'llvm-bpf/bin/file-choice-probe',
                  'handle_binding_fixture.ko': a.switch_observer})
    hold = '''set -eu
bb=/bin/busybox
$bb touch /output/file-choices.published
for attempt in $($bb seq 1 6000); do
 [ ! -e /output/file-choices.observed ] || exit 0
 $bb sleep 0.01
done
exit 124
'''
    path = out/'case4-file-hold.sh'
    path.write_text(hold)
    subprocess.run(['sh', '-n', path], check=True)
    files[path.name] = path
    script = '''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
$bb mkdir -p /case4-ramfs /case4-peer
$bb mount -t ramfs none /case4-ramfs
$bb mount -t tmpfs none /case4-peer
$bb printf '%s\\n' 'case4 ramfs distinct bytes 0123456789' > /case4-ramfs/target
$bb printf '%s\\n' 'case4 tmpfs independent peer abcdef' > /case4-peer/peer
$bb insmod /handle_binding_fixture.ko
echo CASE_REALTIME_START > /dev/console
/file-choice-probe /case4-ramfs/target /output/file-choices /case4-peer/peer \
 > /output/file-choices.stdout 2> /output/file-choices.stderr &
probe=$!
ready=0
for attempt in $($bb seq 1 6000); do
 if [ -e /output/file-choices.ready ]; then ready=1; break; fi
 $bb sleep 0.01
done
[ "$ready" -eq 1 ] || exit 124
set +e
/usr/local/bin/image-link --result /output/publication.json --jit-metadata \
 --objects /switch/image.tsv -- /bin/busybox sh /case4-file-hold.sh \
 > /output/publication.stdout 2> /output/publication.stderr
publication_status=$?
$bb touch /output/file-choices.withdrawn
wait "$probe"
probe_status=$?
set -e
echo "$publication_status" > /output/publication.rc
echo "$probe_status" > /output/file-choices.rc
echo CASE_REALTIME_END > /dev/console
$bb dmesg > /output/dmesg
[ "$publication_status" -eq 0 ] && [ "$probe_status" -eq 0 ]
echo done > /output/done
'''
    if a.switch_probe_peer_same_filesystem:
        script = script.replace('$bb mount -t tmpfs none /case4-peer\n', '')
        script = script.replace('/case4-peer/peer', '/case4-ramfs/peer')
        script = script.replace('/output/file-choices /case4-ramfs/peer ',
                                '/output/file-choices /case4-ramfs/peer same-filesystem ')
    path = out/'launch.sh'
    path.write_text(script)
    subprocess.run(['sh', '-n', path], check=True)
    manifest = dict(image=a.image, observer=str(a.switch_observer),
        package=str(a.switch_package), selected_filesystem='ramfs',
        peer_filesystem='ramfs' if a.switch_probe_peer_same_filesystem else 'tmpfs',
        scope='object-creation view; old/new handles across publication and withdrawal',
        limits='finite splice byte/pointer diagnostic; no pathname or request selector, application benchmark or timing ratio')
    (out/'file-switch.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if not execute:
        record_inputs(a.tree, out/'preparation', [0, 1, 2, 3], extra=(Path(__file__), path, *files.values()))
        print(json.dumps(dict(prepared=str(out), execution='pending', **manifest)))
        return
    from experiments.perf.realtime.run import execute as execute_guest
    execute_guest(a.tree, out, a.image,
                  dict(host_cpus=[0, 1, 2, 3], threads=4, guest_memory_mib=2048),
                  10, files, script, timeout_seconds=180)
    raw = out/'run'
    if any(read(raw, name).strip() != '0' for name in ('publication.rc', 'file-choices.rc')):
        raise ValueError('file lifetime diagnostic failed; raw retained')
    receipt = json.loads(read(raw, 'publication.json'))
    (out/'file-switch-result.json').write_text(json.dumps(dict(
        publication=receipt, observations=read(raw, 'file-choices.csv'), **manifest), indent=2)+'\n')
    print(json.dumps(dict(raw=str(raw), publication=receipt, **manifest)))


def discover_switch_components(a):
    """Retain current operations bindings through the shared image discovery."""
    from runtime.link.components import Components
    from tools.aot.tree import modules
    listed = modules(a.tree)
    out = a.tree/'raw/usecase-applications'/a.run/'discovery'
    Components.discover(listed[0], a.tree/'inputs'/(a.image+'.vmlinux'), work=out,
                        reader=a.tree/'compiler/link-units', source_modules=listed[1:],
                        remarks=['--inline-inputs', a.tree/'inputs/link.json',
                                 '--component-root', a.witness_function],
                        after_initmem=True, task_view=True, report_source=a.switch_source)
    print(json.dumps(dict(catalog=str(out/'selection/catalog.json.gz'),
                          source=a.switch_source, publication='pending')))


def prepare_switch_component(a):
    """Compile discovered operations closures with the existing packager."""
    from runtime.link.components import Components
    from runtime.link.image_source import compile_components
    catalog = Components.open(a.switch_catalog)
    out = a.tree/'raw/usecase-applications'/a.run/'component'
    compiler = a.tree/'compiler'
    image = a.tree/'inputs'/(a.image+'.vmlinux')
    entries, native = compile_components(catalog, None, out, units=a.tree/'units/compilation.json',
                       jobs=int(os.environ.get('JOBS', os.cpu_count() or 1)),
                       linker=compiler/'linker', driver=compiler/'driver',
                       codegen=compiler/'bpf-codegen',
                       packager=compiler/'native-component',
                       native_image=image, environment={'EBPFOS_TYPE_BTF': str(image)})
    if a.switch_bind_image:
        from tools.aot.bind_koperations import TargetBindings, prepare as bind
        from runtime.link.image import prepare
        resolver = TargetBindings(image, census=compiler/'census-unit', ids=compiler/'koperation-ids')
        bound = out/'bound'
        bind(entries, resolver, bound, codegen=compiler/'bpf-codegen',
             source_invariants=True, bind_pools=True)
        entries = json.loads((bound/'entries.json').read_text())
        operations = out.parent/'operations'
        prepare([dict(entry, text_target=False) for entry in entries], operations, pack_objects=True)
        print(json.dumps(dict(package=str(operations/'files.json'), native=native,
                              image=str(image), publication='pending')))
        return
    print(json.dumps(dict(package=str(out/'files.json'), publication='pending')))


def request_workload(a, execute=False):
    """Request-boundary thread binding on the frozen nginx/kernel pair."""
    from experiments.perf.attribution.applications import application_files, python_runtime_files
    from experiments.perf.realtime.run import execute as run_guest
    out=a.tree/'raw/usecase-applications'/a.run
    out.mkdir(parents=True,exist_ok=True)
    files=application_files(a.applications,('nginx',),'postgres')
    files.update(python_runtime_files())
    files['request-choices.py']=Path(__file__).with_name('request_choices.py')
    files['usr/local/bin/image-link']=current_loader(out)
    for prefix,package in [('generic',a.switch_package),('specialized',a.request_package)]:
        files.update({prefix+'/'+name:Path(path) for name,path in
            json.loads((package/'files.json').read_text()).items()})
    prepare='''bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /tmp/nginx/html /tmp/nginx/logs
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/requests/base /sys/fs/cgroup/requests/selected
echo threaded > /sys/fs/cgroup/requests/base/cgroup.type
echo threaded > /sys/fs/cgroup/requests/selected/cgroup.type
/usr/bin/python3.12 -c "from pathlib import Path;Path('/tmp/nginx/html/identity').write_bytes(b'');Path('/tmp/nginx/html/selected.dat').write_bytes(bytes(i%251 for i in range(4096)));Path('/tmp/nginx/html/other.dat').write_bytes(bytes((i+17)%251 for i in range(8192)))"
$bb cat > /tmp/nginx/nginx.conf <<'CONF'
user root;
worker_processes 4;
pid /tmp/nginx/nginx.pid;
error_log /tmp/nginx/logs/error.log warn;
events { worker_connections 1024; }
http { access_log off; sendfile on;
server { listen 127.0.0.1:8080; add_header X-Worker $pid always;
 location / { root /tmp/nginx/html; } } }
CONF
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf
master=$($bb cat /tmp/nginx/nginx.pid)
$bb sleep 0.2
/usr/bin/python3.12 -c 'import sys;from pathlib import Path;master=int(sys.argv[1]);print(" ".join(p.name for p in Path("/proc").iterdir() if p.name.isdigit() and (p/"stat").exists() and (p/"stat").read_text().rsplit(") ",1)[1].split()[1]==str(master)))' "$master" > /output/nginx-workers
for worker in $($bb cat /output/nginx-workers); do
 echo "$worker" > /sys/fs/cgroup/requests/cgroup.procs
 echo "$worker" > /sys/fs/cgroup/requests/base/cgroup.threads
done
'''
    phases=[]
    for index,(phase,moving) in enumerate([('baseline',False),('generic',True),('specialized',True),('rollback',False)]):
        text='set -eu\n'
        windows=[('selected',0),('other',0)] if a.jit_witness else [('warm',5),('measured',30)]
        for count,(label,seconds) in enumerate(windows):
            if a.jit_witness and moving:
                text+=JIT_BEGIN.replace('@WITNESS_FUNCTION@','shmem_file_splice_read').replace(
                    '/output/database.txt','/output/'+phase+'-publication.stdout').replace(
                    'USECASE_JIT_BEGIN 0 database','USECASE_JIT_BEGIN '+str(index*2+count)+' nginx')
            text+=('/usr/bin/python3.12 /request-choices.py --http --phase '+phase+'-'+label+
                (' --only '+label+' --count 8' if a.jit_witness else ' --seconds '+str(seconds))+
                (' --move' if moving else '')+
                ' > /output/'+phase+'-'+label+'.stdout 2> /output/'+phase+'-'+label+'.stderr\n')
            if a.jit_witness and moving:
                text+=JIT_END.split("/bin/busybox printf 'USECASE_JIT_CLOSE",1)[0]
        path=out/(phase+'.sh');path.write_text(text);files[path.name]=path
        if moving:
            phases.append('/usr/local/bin/image-link --result /output/'+phase+'-publication.json '
                '--jit-metadata --cgroup /sys/fs/cgroup/requests/selected --objects /'+phase+
                '/image.tsv -- /bin/busybox sh /'+phase+'.sh > /output/'+phase+
                '-publication.stdout 2> /output/'+phase+'-publication.stderr\n')
        else:phases.append('/bin/busybox sh /'+phase+'.sh\n')
    finish=''
    if a.jit_witness:
        finish="/bin/busybox printf 'USECASE_JIT_CLOSE\\n' > /dev/ttyS0\nread -r reply < /dev/ttyS0\n"
    script=SETUP+prepare+'echo CASE_REALTIME_START > /dev/console\n'+''.join(phases)+finish+'''nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
echo CASE_REALTIME_END > /dev/console
echo done > /output/done
'''
    script=with_map_create_version(a,out,files,script)
    (out/'launch.sh').write_text(script)
    subprocess.run(['sh','-n',out/'launch.sh'],check=True)
    if not execute:
        print(json.dumps(dict(prepared=str(out),guest=False,image_build=False)));return
    def boot(extra=(),callback=None):
        run_guest(a.tree,out,a.image,dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,
            extra_qemu_args=extra),140,files,script,timeout_seconds=600,serial_observer=callback)
    if a.jit_witness:
        observed_jit_boot(a.tree,a.image,out,boot,'nginx')
    else:boot()
    raw=out/'run';results={}
    for phase in ('baseline','generic','specialized','rollback'):
        results[phase]={label:json.loads(read(raw,'request-'+phase+'-'+label+'.json'))
            for label in (('selected','other') if a.jit_witness else ('measured',))}
        if phase in ('generic','specialized'):
            results[phase]['publication']=json.loads(read(raw,phase+'-publication.json'))
    (out/'request-results.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results))


def prepare_switch_operations(a):
    """Retain the component's operations bindings without its task-entry view."""
    from runtime.link.image import prepare
    if a.switch_current:
        from runtime.link.components import Components
        from tools.aot.elf import ELF
        from tools.aot.bind_koperations import TargetBindings, prepare as bind
        catalog = Components.open(a.switch_catalog)
        bindings = [binding for component in catalog.list() for binding in component['bindings']]
        entries = json.loads((a.tree/'inputs/prepared/entries.json').read_text())
        image = a.tree/'inputs'/(a.image+'.vmlinux')
        elf = ELF(image, relocatable=False, machine=None)
        symbols = {elf.symbol_name(symbol):(symbol, section)
                   for symbol, section in zip(elf.symbols, elf.symbol_sections)}
        for binding in bindings:
            symbol, section = symbols[binding['table']]
            binding.update(native_section=elf.sections[section].name,
                           native_offset=symbol[4]-elf.sections[section].header[3])
        targets = {binding['function'] for binding in bindings}
        selected = [dict(entry, text_target=False,
                         operations_bindings=[b for b in bindings if b['function']==entry['target']],
                         load_ir=str(Path(entry['object']).parent/'load.bc'))
                    for entry in entries if entry['target'] in targets]
        bound = a.tree/'raw/usecase-applications'/a.run/'bound'
        compiler = a.tree/'compiler'
        # An image census entry has its body and private callees, but no
        # operations-map marker. Pass its retained IR through the existing
        # component packager before target rebinding; operations.tsv alone
        # cannot cause libbpf to prepare an absent map.
        from runtime.link.pipeline import run
        packaged = bound.parent/'packaged'
        packaged.mkdir(parents=True, exist_ok=True)
        tables = {table['symbol']:table for component in catalog.list()
                  for table in component.get('operations_tables', [])}
        for index, entry in enumerate(selected):
            entry_tables = {}
            for binding in entry['operations_bindings']:
                table = dict(tables[binding['table']])
                for key in ('marker','native_section','native_offset'):
                    if key in binding:
                        table[key] = binding[key]
                entry_tables[table['symbol']] = table
            description = packaged/f'component-{index}.json'
            description.write_text(json.dumps(dict(members=[entry['program']],
                entry_points=[entry['program']], operations_tables=list(entry_tables.values())))+'\n')
            output = packaged/f'component-{index}.bc'
            run(packaged, f'package-{index}', [str(compiler/'native-component'), '--ir',
                str(description), entry['load_ir'], str(output)])
            if a.switch_length is not None:
                assumed=packaged/f'assumed-{index}.bc'
                run(packaged,f'assume-{index}',[str(compiler/'version-object'),str(output),str(assumed),'',
                    '--constant-argument='+entry['program']+':3:'+str(a.switch_length)])
                optimized=packaged/f'specialized-{index}.bc'
                run(packaged,f'optimize-{index}',['opt-18','-passes=default<O2>',str(assumed),'-o',str(optimized)])
                output=optimized
            entry['load_ir'] = str(output)
        resolver = TargetBindings(image, census=compiler/'census-unit', ids=compiler/'koperation-ids')
        bind(selected, resolver, bound, codegen=compiler/'bpf-codegen',
             source_invariants=True, bind_pools=True)
        entries = json.loads((bound/'entries.json').read_text())
    else:
        entries = json.loads((a.switch_package/'entries.json').read_text())
    out = a.tree/'raw/usecase-applications'/a.run/'operations'
    prepare([dict(entry, text_target=False) for entry in entries], out, pack_objects=True)
    print(json.dumps(dict(package=str(out/'files.json'), publication='pending')))


def argument_parser():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--applications', type=Path, default=Path('/workspaces/store/apps/static'))
    p.add_argument('--case', choices=('q2', 'q3'), default='q3')
    p.add_argument('--cpu', default='host')
    p.add_argument('--policy', choices=('original','candidate'))
    p.add_argument('--sync-only', action='store_true',
                   help='four-page normal readaround without asynchronous continuation')
    p.add_argument('--image', choices=('native', 'aot'), default='native')
    p.add_argument('--run', required=True)
    p.add_argument('--switch-probe-file', help='observe old and selected handles across withdrawal, in the server cgroup')
    p.add_argument('--switch-probe-peer-file', help='also byte-check a different-filesystem file from the same process')
    p.add_argument('--switch-probe-peer-same-filesystem', action='store_true',
                   help='expect a distinct peer inode to inherit the same matching object-creation view')
    p.add_argument('--switch-objects', action='store_true',
                   help='select at object creation while leaving the task view unselected')
    p.add_argument('--switch-process-tree', action='store_true',
                   help='restrict publication to the selected server master process and descendants')
    p.add_argument('--switch-source', default='/mm/shmem.c',
                   help='source selection for the existing operations component discovery')
    p.add_argument('--switch-catalog', type=Path,
                   help='current discovery catalog for operations component preparation')
    p.add_argument('--switch-package', type=Path,
                   help='existing loader package; with --jit-witness prepare, its parent is the original binding work directory')
    p.add_argument('--switch-global', action='store_true',
                   help='publish the package globally after service warmups; start timed clients and compilation while live')
    p.add_argument('--switch-pairs',type=int,default=0,
                   help='alternate image/upstream versions of the same compilation plus services workload')
    p.add_argument('--switch-diagnostic', action='store_true',
                   help='untimed diagnostic: retain existing phase and loader output on the serial console')
    p.add_argument('--capture-loader',action='store_true',
                   help='read existing before/live/rollback inventories during a global component run')
    p.add_argument('--switch-observer', type=Path,
                   help='existing observer module compatible with the selected image; file-only diagnostic builds none')
    p.add_argument('--switch-application', choices=('nginx', 'redis', 'database', 'build'), default='nginx')
    p.add_argument('--build-workload',choices=('libbpf','linux','linux-kernel','llvm','npm'),default='libbpf',
                   help='installed-toolchain workload beside the services')
    p.add_argument('--build-lease-ms',type=int,
                   help='set PR_SET_APPLICATION_REQUEST on the build controller for this many ms; '
                        'lets a loaded version see a request identity (W2)')
    p.add_argument('--build-data-disk',type=Path,
                   help='installed userland and tracked source data for concurrent guest compilation')
    p.add_argument('--build-cgroup-path',type=Path,
                   help='same explicit guest build cgroup for both control and candidate arms')
    p.add_argument('--peer-services',action='store_true',help='trusted peer nginx and PostgreSQL share the peer cgroup')
    p.add_argument('--guest-memory-mib',type=int,default=2048,help='retained experiment plan guest memory')
    p.add_argument('--service-data-disk',type=Path,help='existing ext4 data disk, snapshot writes only')
    p.add_argument('--workload-controller',type=Path,help='committed experiment controller beside continuing services')
    p.add_argument('--workload-setup',type=Path,help='committed observation setup before clients start')
    p.add_argument('--workload-files',type=Path,help='data-only map of retained controller inputs')
    p.add_argument('--workload-argument',help='controller arm name')
    p.add_argument('--repeat-clients',action='store_true',help='repeat unchanged30s client windows while the controller runs')
    p.add_argument('--scope-from-start',action='store_true',help='hold the scoped version before starting its application')
    p.add_argument('--load-verified-tiers',action='store_true',help='use existing normal-load mode for manifest verified entries; retain actual loader verdicts')
    p.add_argument('--container-hook',type=Path,help='committed container workload in the selected server mount/UTS/IPC namespaces')
    p.add_argument('--preload-switch',action='store_true',help='load the kept package before warmups, then activate its task binding mid-run')
    p.add_argument('--observe-files', action='store_true',
                   help='untimed diagnostic: capture existing filemap/readahead tracepoints')
    p.add_argument('--verify-only', action='store_true',
                   help='witness: normal proof through the existing exporter, no publication')
    p.add_argument('--witness-function', default='filemap_fault',
                   help='original prepared function to observe in the untimed JIT witness')
    p.add_argument('--jit-subprograms',action='store_true',
                   help='retain actual BPF program info, JIT subprogram addresses and BTF in the witness guest')
    p.add_argument('--witness-program',help='loaded program containing the observed subprogram')
    p.add_argument('--witness-type-id',type=int,help='retained actual program-BTF function ID for an untimed subprogram observation')
    p.add_argument('--debug-list-fault',action='store_true',help='untimed debugger corruption/repair inside the selected Linux list checker')
    observation = p.add_mutually_exclusive_group()
    observation.add_argument('--profile-kernel', action='store_true',
                             help='diagnostic: sample an overlap prefix via the existing QMP sampler')
    p.add_argument('--profile-task-context',action='store_true',
                   help='untimed profile-kernel diagnostic with stopped-CPU task/cgroup and ORC caller association')
    observation.add_argument('--jit-witness', action='store_true',
                             help='untimed original-body call witness using the current prepared object')
    p.add_argument('--records', type=int, default=2000000)
    p.add_argument('--operations', type=int, default=2000000)
    p.add_argument('--duration', type=int, default=60)
    p.add_argument('--read-ahead-kb', type=int,
                   help='existing device readahead control, applied before files open')
    p.add_argument('--map-create-out', type=Path,
                   help='host evidence output or approved component-version directory')
    p.add_argument('--map-create-entry', default='map_create',
                   help='entry holding the approved map_create version; syscall holders reuse its retained Source IR')
    p.add_argument('--map-create-register-abi',action='store_true',
                   help='reuse captured Source and apply LLVM deadargelim to restore the image entry register layout')
    p.add_argument('--map-create-package', type=Path,
                   help='prepared native/aot package held globally while case4 runs')
    p.add_argument('--operations-trace', action='store_true',
                   help='untimed diagnostic: record native update-path entry/return events')
    p.add_argument('--request-package', type=Path,
                   help='finite request correctness witness beside the unchanged real applications')
    p.add_argument('--switch-bind-image', action='store_true',
                   help='bind a newly prepared component to this image and emit its operations-only package')
    p.add_argument('--switch-current', action='store_true',
                   help='reuse current image entries for every operation named by the catalog; no source compilation')
    p.add_argument('--switch-length',type=int,
                   help='specialize the operation entry length argument for the selected request class')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('action', nargs='?', choices=('map-create-evidence', 'map-create-prepare', 'prepare', 'prepare-switches', 'switch-discover', 'switch-component', 'switch-operations', 'request-prepare', 'request-run', 'switch-prepare', 'switch-run', 'switch-summarize', 'profile-summarize', 'switch-observer', 'file-switch-observer', 'file-switch-prepare', 'file-switch-run', 'measure', 'witness', 'summarize'), default='measure')
    return p


def main():
    a = argument_parser().parse_args()
    if a.profile_task_context:a.profile_kernel=True
    a.map_create_out = a.map_create_out or a.tree/'raw/case4-map-create-20261122'
    if a.switch_pairs:
        switch_pairs(a)
        return
    if a.dry_run:
        print(json.dumps(dict(action=a.action, image=a.image, package=str(a.map_create_package),
            out=str(a.map_create_out), guest=False, image_build=False,
            component_compile=a.action == 'map-create-prepare')))
        return
    if a.action == 'map-create-evidence':
        map_create_evidence(a)
        return
    if a.action == 'map-create-prepare':
        prepare_map_create(a)
        return
    if a.action in ('file-switch-observer', 'switch-observer'):
        from runtime.native.native_build import observer_module
        module = observer_module(a.tree/'build', a.tree/'kernel', a.tree/'runtime-observer',
            pahole=ROOT/'scripts/pahole-globals.sh', fixture=ROOT/'runtime/tests/handle_binding_fixture.c',
            prepare=False, cflags=('-DHANDLE_FILE_ONLY',) if a.action == 'file-switch-observer' else ())
        print(json.dumps(dict(observer=str(module), image_build=False)))
        return
    if a.action in ('file-switch-prepare', 'file-switch-run'):
        file_switch_workload(a, execute=a.action == 'file-switch-run')
        return
    if a.action in ('request-prepare','request-run'):
        request_workload(a,execute=a.action=='request-run')
        return
    if a.action == 'switch-operations':
        prepare_switch_operations(a)
        return
    if a.action == 'switch-discover':
        discover_switch_components(a)
        return
    if a.action == 'switch-component':
        prepare_switch_component(a)
        return
    if a.action == 'profile-summarize':
        summarize_profile(a.tree/'raw/usecase-applications'/a.run,a.tree/'inputs'/(a.image+'.vmlinux'))
        return
    if a.action == 'switch-summarize':
        summarize_switch_workload(a)
        return
    if a.action in ('switch-prepare', 'switch-run'):
        switch_workload(a, execute=a.action == 'switch-run')
        return
    if a.action == 'prepare-switches':
        prepare_switches(a)
        return
    if a.jit_witness:
        a.policy = 'original'
    if a.action == 'prepare':
        prepare_policy(a.tree, a.run, a.image, a.sync_only, a.jit_witness,
                       a.witness_function, a.switch_package)
        return
    if a.action == 'witness':
        if a.jit_witness:
            measure_application(a)
            return
        (verify_policy if a.verify_only else witness_policy)(a)
        return
    if a.action == 'summarize':
        summarize_application(a)
    else:
        measure_application(a)


if __name__ == '__main__': main()
