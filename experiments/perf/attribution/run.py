"""Where does a workload spend execution time? Sample the guest's vCPUs.

Boots the tree's Native or compiled (aot) image, runs one workload in a loop and
reads every vCPU's instruction pointer through QMP while it runs
(tools/kvm_guest/rip_sampler.py). Samples are counted by symbol of that boot's own
/proc/kallsyms, which names JIT programs too, so the compiled image's extra time can
be set against the same workload on the Native base.

workloads: fork (fork, exit, wait of an empty subshell), pread (the shared
low-level file-read workload).
usage (queue: python3 -m tools.jobs submit --kvm --lane CORE -- ...):
  python3 experiments/perf/attribution/run.py --tree T --out DIR --image native|aot
      --workload fork|pread [--samples 3000 --interval 0.1 --delay 20]
"""
import argparse
import csv
import gzip
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.memory import pin_vcpus  # noqa: E402
from tools.kvm_guest.rip_sampler import OrcCaller, sample_rips, symbols_of, symbol_counts  # noqa: E402
from runtime.measure.host_contention import observe_host, contention_metrics

LOOPS = {
    'fork': 'i=0\nwhile [ $i -lt {count} ]; do ( : ); i=$((i+1)); done\n',
    'pread': 'i=0\nwhile [ $i -lt {count} ]; do /low-level file-read > /dev/null; i=$((i+1)); done\n',
}
LAUNCH = '''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox cat /proc/kallsyms > /output/kallsyms
/bin/busybox awk '$3 == "_stext" {{print "PERF_TEXT_START " $1}}' /proc/kallsyms > /dev/console
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo PERF_ATTRIBUTION_START > /dev/console
read start _ < /proc/uptime
{loop}
read end _ < /proc/uptime
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo PERF_ATTRIBUTION_END > /dev/console
echo "{count} $start $end" > /output/elapsed
/bin/busybox dmesg > /output/dmesg
'''


def profile_launch(workload, count, seconds, mapped_pages=None):
    """Repeat the existing workload long enough for a diagnostic sample cohort."""
    if workload == 'file-stat':
        action, units = '/low-level file-stat >> /output/file-stat-batches.csv', 1048576
    elif mapped_pages is not None:
        action = (f'PROFILE_FORK_PAGES={mapped_pages} /syscall-bench fork-map {count}'
                  ' >> /output/fork-map-batches.csv')
        units = count
    else:
        action, units = LOOPS[workload].format(count=count), count
    loop = (f'units=0\nread profile_begin _ < /proc/uptime\n'
            f'profile_until=$(( ${{profile_begin%.*}} * 100 + 1${{profile_begin#*.}} - 100 + {seconds} * 100 ))\n'
            'while :; do\n'+action+'\n'
            f' units=$((units+{units}))\n'
            ' read profile_now _ < /proc/uptime\n'
            ' [ "$(( ${profile_now%.*} * 100 + 1${profile_now#*.} - 100 ))" -lt "$profile_until" ] || break\n'
            'done\n')
    return LAUNCH.format(loop=loop, count='$units')


def nginx_launch(seconds):
    from experiments.perf.attribution.applications import launch_for
    launch=launch_for(('nginx',),'sqlite',5,seconds,1000000)
    command=f'wrk --latency -t4 -c32 -d{seconds}s http://127.0.0.1:8080/ > /output/nginx.txt 2>&1'
    before='/bin/busybox cat /proc/kallsyms > /output/kallsyms\n/bin/busybox cat /proc/stat > /output/contention-start.stat\n/bin/busybox echo PERF_ATTRIBUTION_START > /dev/console\n'
    after='\n/bin/busybox cat /proc/stat > /output/contention-end.stat\necho PERF_ATTRIBUTION_END > /dev/console\n'
    return launch.replace(command,before+command+after)


def record_inputs(tree, output, cpus, extra=()):
    """Record paths, sizes and make timestamps for the measured inputs."""
    paths = [tree/'inputs'/name for name in (
        'native.bzImage', 'aot.bzImage', 'native.vmlinux', 'aot.vmlinux',
        'feature-bits.tsv', 'export/bound-manifest.json')]
    paths += [tree/'build/.config', tree/'compiler/bpf-codegen', Path(__file__), *extra]

    def identity(path):
        path = Path(path).resolve()
        if not path.is_file():
            return dict(path=str(path), missing=True)
        stat = path.stat()
        return dict(path=str(path), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)

    with ThreadPoolExecutor() as pool:
        artifacts = list(pool.map(identity, paths))
    output.mkdir(parents=True, exist_ok=True)
    # Reusing a run name must not replace the previous measurement identity.
    with (output/'inputs.json').open('x') as stream:
        json.dump(dict(tree=str(tree), cpus=cpus, artifacts=artifacts), stream, indent=2)
        stream.write('\n')


def boot_diagnostic(tree, output, image, timeout):
    """Observe stopped KVM CPUs before QEMU exits after an early shutdown."""
    from tools.kvm_guest.memory import QMP
    record_inputs(tree, output, 4, extra=(image,))
    stop = threading.Event()
    report = dict(image=str(image), diagnostic_only=True, statuses=[])
    with tempfile.TemporaryDirectory(prefix='boot-observer-', dir='/var/tmp') as control:
        socket = Path(control)/'control'

        def observe():
            qmp = None
            try:
                while not stop.wait(.05):
                    try:
                        qmp = QMP(socket)
                        break
                    except OSError:
                        pass
                if qmp is None:
                    return
                started = time.monotonic()
                previous = None
                while not stop.wait(.05):
                    state = qmp.command('query-status')
                    if state != previous:
                        report['statuses'].append(dict(seconds=time.monotonic()-started,
                                                       **state))
                        previous = state
                    if state['status'] in ('shutdown', 'guest-panicked', 'internal-error', 'io-error'):
                        report['stopped_state'] = state
                        for name, command in (('registers', 'info registers -a'),
                                              ('cpus', 'info cpus'),
                                              ('instructions', 'x /16i $pc')):
                            report[name] = qmp.command('human-monitor-command',
                                                      {'command-line': command})
                        (output/'stopped-cpus.json').write_text(json.dumps(report, indent=2)+'\n')
                        try:
                            qmp.command('quit')
                        except (OSError, RuntimeError):
                            pass
                        break
            except (OSError, RuntimeError) as error:
                report['observer_error'] = str(error)
            finally:
                if qmp is not None:
                    qmp.close()

        observer = threading.Thread(target=observe, daemon=True)
        observer.start()
        try:
            guest(output/'staging', output, image, {},
                  '/bin/busybox cat /proc/version > /output/version\n', 'boot',
                  memory_mib=2048, cpus=4, timeout_seconds=timeout,
                  kernel_args='earlycon=uart,io,0x3f8,115200 loglevel=8',
                  extra_qemu_args=('-no-shutdown', '-qmp', f'unix:{socket},server=on,wait=off',
                                   '-d', 'int,cpu_reset,guest_errors', '-D', str(output/'qemu.log')))
            report['guest_completed'] = True
        except RuntimeError as error:
            report.update(guest_completed=False, guest_error=str(error))
        finally:
            stop.set()
            observer.join(timeout=30)
    (output/'boot-diagnostic.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', choices=('native', 'aot'), required=True)
    parser.add_argument('--workload', choices=sorted([*LOOPS,'nginx','file-stat']))
    parser.add_argument('--boot-diagnostic', action='store_true',
                        help='capture an early shutdown through the shared QMP observer')
    parser.add_argument('--kernel-image', type=Path,
                        help='explicit image for the untimed boot diagnostic')
    parser.add_argument('--count', type=int, help='loop count; nginx uses timed seconds (default120)')
    parser.add_argument('--applications',type=Path,help='shared static bundle for nginx')
    parser.add_argument('--cpus',default='0-3')
    parser.add_argument('--pin-vcpus', action='store_true',
                        help='bind each guest vCPU to one host CPU in the selected set')
    parser.add_argument('--resume',action='store_true',help='reanalyze retained RIP samples; run missing arms')
    parser.add_argument('--samples', type=int, default=400)
    parser.add_argument('--interval', type=float, default=0.1)
    parser.add_argument('--delay', type=float, default=3)
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--profile-seconds', type=int,
                        help='diagnostic only: repeat original batches for this many guest seconds')
    parser.add_argument('--fork-mapped-pages', type=int,
                        help='diagnostic only: fork a process holding this many touched 4KiB pages')
    parser.add_argument('--prepared-tools', action='store_true',
                        help='mapped-page diagnostic: consume existing shared helpers without invoking their build')
    parser.add_argument('--callers', action='store_true',
                        help='pause each sample round and read one ordinary caller using image ORC')
    args = parser.parse_args()
    tree = args.tree.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    image = tree/'inputs'/(args.image+'.bzImage')
    if args.boot_diagnostic:
        return boot_diagnostic(tree, args.out, (args.kernel_image or image).resolve(), args.timeout)
    if args.workload is None:
        parser.error('--workload is required for workload attribution')
    subprocess.run(['taskset','-cp',args.cpus,str(__import__('os').getpid())],check=True,stdout=subprocess.DEVNULL)
    count = args.count or {'fork': 300000, 'pread': 300, 'nginx':120, 'file-stat':1}[args.workload]
    replay=args.resume and (args.out/'rips-raw.txt').is_file()
    files={'low-level':tree/'inputs/workloads/low-level'}
    if args.profile_seconds is not None and (args.profile_seconds <= 0 or args.workload == 'nginx'):
        parser.error('profile duration must be positive and use fork, pread or file-stat')
    if args.fork_mapped_pages is not None:
        if args.workload != 'fork' or not args.profile_seconds or args.fork_mapped_pages < 0:
            parser.error('mapped pages requires a fork diagnostic and a nonnegative page count')
        from experiments.perf.attribution.syscalls import workload_files
        bench, _, _ = workload_files(tree, prepared=args.prepared_tools or replay)
        files['syscall-bench'] = bench
    if args.workload=='nginx':
        if args.applications is None:
            parser.error('nginx attribution needs --applications')
        from experiments.perf.attribution.applications import application_files
        files=application_files(args.applications.resolve(),('nginx',),'sqlite')
        launch=nginx_launch(count)
    elif args.profile_seconds:
        launch = profile_launch(args.workload, count, args.profile_seconds, args.fork_mapped_pages)
    elif args.workload == 'file-stat':
        launch = LAUNCH.format(loop='/low-level file-stat > /output/file-stat.csv', count=1048576)
    else:
        launch = LAUNCH.format(loop=LOOPS[args.workload].format(count=count), count=count)
    if replay:
        rips=[int(line,16) for line in (args.out/'rips-raw.txt').read_text().splitlines()]
        kallsyms=args.out/'kallsyms'
    else:
        record_inputs(tree,args.out,args.cpus,extra=(Path(__file__),*files.values()))
        subprocess.run(['bash', '-n'], input=launch, text=True, check=True)
        rips, stop, started = [], threading.Event(), threading.Event()
        serial_seen=bytearray()
        pinned=[]
        caller = OrcCaller(tree/'inputs'/(args.image+'.vmlinux')) if args.callers else None
        slide, samples, sampler_diagnostics = [], [], {}
        def serial_callback(process, data):
            if args.pin_vcpus and not pinned:
                pinned.extend(pin_vcpus(socket, sorted(os.sched_getaffinity(0))))
                (args.out/'pinning.json').write_text(json.dumps(pinned, indent=2)+'\n')
            serial_seen.extend(data)
            marker = re.search(rb'PERF_TEXT_START ([0-9a-fA-F]+)\r?\n', serial_seen)
            if marker and caller is not None and not slide:
                slide.append(int(marker[1],16)-caller.text_start)
            if b'PERF_ATTRIBUTION_START' in serial_seen:
                started.set()
            if b'PERF_ATTRIBUTION_END' in serial_seen:
                stop.set()
            del serial_seen[:-256]
        def collect(socket):
            while not stop.is_set() and not started.wait(.5):
                pass
            if not stop.is_set():
                sample_rips(socket,args.samples,args.delay,rips,stop,args.interval,
                            caller=caller,slide=slide,records=samples,diagnostics=sampler_diagnostics)
        with tempfile.TemporaryDirectory(prefix='attribution-', dir='/var/tmp') as control:
            socket = Path(control)/'control'
            sampler = threading.Thread(target=collect, daemon=True,args=(socket,))
            observer = threading.Thread(target=observe_host, args=(args.out, pinned, started, stop))
            sampler.start()
            observer.start()
            work = Path(control)/'work'
            work.mkdir()
            try:
                guest(work, args.out, image, files, launch, 'run',
                      memory_mib=2048, timeout_seconds=args.timeout, retire_staging=True,
                      on_serial=serial_callback,
                      extra_qemu_args=['-qmp', f'unix:{socket},server=on,wait=off'])
            finally:
                stop.set()
                sampler.join(timeout=30)
                observer.join()
                with gzip.open(args.out/'samples.jsonl.gz','wt') as stream:
                    for sample in samples:
                        stream.write(json.dumps(sample)+'\n')
                (args.out/'sampler.json').write_text(json.dumps(dict(
                    requested_rounds=args.samples, actual_samples=len(rips), callers=args.callers,
                    runtime_text_slide=slide, profile_seconds=args.profile_seconds,
                    mapped_pages=args.fork_mapped_pages, **sampler_diagnostics,
                    scope='QMP instrumentation; paused ORC sampling is not paired benchmark timing'),indent=2)+'\n')
                if args.profile_seconds:
                    record_inputs(tree,args.out/'completed-inputs',args.cpus,
                                  extra=(Path(__file__),*files.values()))
        (args.out/'contention.json').write_text(json.dumps(contention_metrics(args.out),indent=2)+'\n')
        kallsyms = args.out/'kallsyms'
        kallsyms.write_bytes(gzip.decompress((args.out/'run/kallsyms.gz').read_bytes()))
    starts, names = symbols_of(kallsyms=kallsyms)
    import bisect
    from collections import Counter
    counts = symbol_counts(starts, names, rips)
    if not replay:
        (args.out/'rips-raw.txt').write_text(''.join('%x\n' % rip for rip in rips))
    with (args.out/'rips.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['symbol', 'samples'])
        writer.writerows(counts.most_common())
    retained = args.out/'samples.jsonl.gz'
    if retained.is_file():
        statuses, callers = Counter(), Counter()
        def symbol(address):
            index = bisect.bisect_right(starts,address)-1
            return names[index] if index >= 0 and address >= 0xffff800000000000 else hex(address)
        for line in gzip.open(retained,'rt'):
            sample = json.loads(line)
            caller = sample.get('caller',dict(status='not_requested'))
            statuses[caller['status']] += 1
            if caller['status'] == 'orc_call':
                callers[symbol(sample['registers']['RIP']),symbol(caller['call_site'])] += 1
        with (args.out/'callers.csv').open('w',newline='') as stream:
            writer = csv.writer(stream); writer.writerow(['symbol','caller','samples'])
            writer.writerows((*key,value) for key,value in callers.most_common())
        (args.out/'caller-status.json').write_text(json.dumps(dict(statuses),indent=2)+'\n')
    idle = ('native_safe_halt', 'default_idle', 'arch_cpu_idle', 'do_idle', 'default_idle_call', 'acpi_safe_halt')
    busy = Counter({name: n for name, n in counts.items() if name not in idle})
    if args.workload=='nginx':
        text=gzip.decompress((args.out/'run/nginx.txt.gz').read_bytes()).decode()
        responses=int(re.search(r'(\d+) requests in ',text)[1])
        rate=float(re.search(r'Requests/sec:\s+([\d.]+)',text)[1])
        elapsed=(str(responses),'0',str(responses/rate))
        if not rips or (not replay and not started.is_set()):
            raise ValueError('nginx timed phase produced no RIP samples')
    else:
        elapsed = gzip.decompress((args.out/'run/elapsed.gz').read_bytes()).decode().split()
    seconds = float(elapsed[2]) - float(elapsed[1])
    (args.out/'elapsed.txt').write_text('%s work units in %.2f s: %.2f us per unit (instrumented)\n' % (elapsed[0], seconds, seconds*1e6/int(elapsed[0])))
    print(json.dumps(dict(image=str(image), workload=args.workload, rips=len(rips), busy=sum(busy.values()),
                          user_or_unknown_samples=sum(n for name,n in counts.items() if name.startswith('0x')),
                          instrumented=True,replayed=replay,
                          iterations=int(elapsed[0]), seconds=seconds,
                          top=busy.most_common(15))))


if __name__ == '__main__':
    main()
