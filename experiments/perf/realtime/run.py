"""Standard cyclictest under stress-ng and PostgreSQL, using the shared guest.

The short Native pilot tests the workload plumbing. Pairs alternate boot order
and retain every per-thread maximum; sampled attribution is a separate phase.
"""
import argparse
import ast
import csv
import gzip
import json
import os
import re
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import SETUP, application_files, application_launch, parse, require_static_binary, ros2_runtime_files, runtime_library_path
from experiments.perf.attribution.run import record_inputs
from tools.kvm_guest import guest
from tools.kvm_guest.memory import pin_vcpus
from tools.kvm_guest.rip_sampler import sample_rips, symbolize
from runtime.measure.native_trace import capture_start, capture_end, captured_path, wakeup_context

HERE = Path(__file__).resolve().parent


def launch(config, seconds, tools_only=False, postgres_integrity=False, traced=False):
    text = application_launch(('database',), 'postgres', config['warmup_seconds'], seconds, 1000000,
                              postgres_integrity=postgres_integrity)
    timed = next(line for line in text.splitlines()
                 if line.startswith('pgbench ') and '/output/database.txt' in line)
    before = f'''/bin/busybox cat /proc/kallsyms > /output/kallsyms
ulimit -l unlimited
echo CASE_REALTIME_START > /dev/console
cyclictest -a0-{config['threads']-1} -t{config['threads']} -p{config['priority']} -i{config['period_us']} -d0 -m -q -D{seconds}s --histogram=10000 --json=/output/cyclic.json > /output/cyclic.txt 2>/output/cyclic.stderr &
cyclic_pid=$!
stress-ng --cpu {config['stress_cpu_workers']} --vm {config['stress_vm_workers']} --vm-bytes {config['stress_vm_bytes']} --vm-keep --timeout {seconds+5}s --metrics-brief --verify > /output/stress.txt 2>/output/stress.stderr &
stress_pid=$!
'''
    after = '''set +e
wait "$cyclic_pid"
echo $? > /output/cyclic.rc
wait "$stress_pid"
echo $? > /output/stress.rc
set -e
echo CASE_REALTIME_END > /dev/console
'''
    if traced:
        events = ('sched/sched_wakeup', 'sched/sched_switch',
                  'timer/hrtimer_start', 'timer/hrtimer_expire_entry', 'timer/hrtimer_expire_exit',
                  'irq/irq_handler_entry', 'irq/irq_handler_exit', 'irq/softirq_entry', 'irq/softirq_exit')
        prepare_trace = capture_start(events, filters={
            'sched/sched_wakeup': 'comm == "cyclictest"',
            'sched/sched_switch': 'prev_comm == "cyclictest" || next_comm == "cyclictest"'},
            stack_events=('sched/sched_wakeup',), stream_prefix='latency')
        before = before.replace('echo CASE_REALTIME_START', prepare_trace+'echo CASE_REALTIME_START')
        before = before.replace('--histogram=10000', '--histogram=10000 --breaktrace=10000 --tracemark')
        after = after.replace('echo $? > /output/cyclic.rc',
                              'echo $? > /output/cyclic.rc\n'+capture_end('latency', streamed=True))
    # Preserve the existing database setup, warmup, timed client and shutdown.
    if tools_only:
        # The network rung omits POSIX interval timers. Bound this diagnostic
        # by work counts so an unavailable alarm cannot leave stress running.
        before = before.replace(f'-D{seconds}s', f'-l{seconds*1000}')
        before = before.replace(f'--timeout {seconds+5}s', '--cpu-ops 100 --vm-ops 10')
        before += '''( /bin/busybox sleep 8
  /bin/busybox cat /output/cyclic.stderr /output/stress.stderr > /dev/console
  echo "diagnostic process stop: $cyclic_pid $stress_pid" > /dev/console
  kill -TERM "$cyclic_pid" "$stress_pid" 2>/output/diagnostic-stop.stderr
) &
'''
        return SETUP + before + after + '\necho done > /output/done\n'
    return text.replace(timed, before + timed + '\n' + after)


def read(run, name):
    return gzip.decompress((run/(name+'.gz')).read_bytes()).decode()


def cyclic_result(text):
    """rt-tests 2.11 emits -nan for a thread stopped before its first cycle.

    Preserve quoted strings; missing observations become null, never zero.
    The raw producer output remains unchanged in the retained guest capture.
    """
    token = re.compile(r'"(?:[^"\\]|\\.)*"|(?P<missing>-?\bnan\b)', re.IGNORECASE)
    normalized = token.sub(lambda match: 'null' if match.group('missing') else match[0], text)
    return json.loads(normalized, parse_constant=lambda value: None)


def host_snapshot(pinned, include_processes=False):
    """Observe visible host scheduling without reading argv or environments."""
    result = dict(wall_ns=time.time_ns(), monotonic_ns=time.monotonic_ns(),
                  loadavg=Path('/proc/loadavg').read_text().strip(),
                  cpu_stat=[line for line in Path('/proc/stat').read_text().splitlines()
                            if line.split()[0].startswith('cpu')], vcpus=[])
    try:
        result['cpu_pressure'] = Path('/proc/pressure/cpu').read_text()
    except OSError as error:
        result['cpu_pressure_error'] = str(error)
    for pin in tuple(pinned):
        row = dict(pin)
        try:
            row['schedstat'] = list(map(int, (Path('/proc')/str(pin['tid'])/'schedstat').read_text().split()))
            row['actual_host_cpus'] = sorted(os.sched_getaffinity(pin['tid']))
        except OSError as error:
            row['observation_error'] = str(error)
        result['vcpus'].append(row)
    if include_processes:
        # Only process IDs, command names and CPU use. The process namespace
        # may hide host Kata/CI guests; absence here cannot prove exclusivity.
        for key, command in (
            ('visible_processes', ['ps', '-e', '-o', 'pid,ppid,comm,psr,pcpu']),
            ('running_queue_jobs', ['pueue', '-c', '/workspaces/store/queue/pueue.yml',
                                    'status', 'columns=id,status,label,start', 'status=running'])):
            try:
                observed = subprocess.run(command, capture_output=True, text=True, timeout=2)
                result[key] = dict(returncode=observed.returncode, stdout=observed.stdout,
                                   stderr=observed.stderr)
            except (OSError, subprocess.TimeoutExpired) as error:
                result[key] = dict(observation_error=str(error))
    return result


def cpu_counters(text):
    return {row[0]: list(map(int, row[1:])) for line in text.splitlines()
            if (row := line.split()) and (row[0] == 'cpu' or row[0][3:].isdigit())}


def contention_metrics(output):
    """Keep steal counters and vCPU runqueue delay separate from kernel time."""
    result = dict(scope='guest marker window; visible host process namespace; no outlier exclusion')
    run = output/'run'
    if all((run/(name+'.gz')).is_file() for name in ('contention-start.stat', 'contention-end.stat')):
        start, end = (cpu_counters(read(run, name)) for name in
                      ('contention-start.stat', 'contention-end.stat'))
        rows = {}
        for cpu in start.keys() & end.keys():
            # guest/guest_nice are already included in user/nice. Linux's
            # first eight fields include steal and count each tick once.
            delta = [b-a for a, b in zip(start[cpu][:8], end[cpu][:8])]
            total = sum(delta)
            rows[cpu] = dict(delta_ticks=delta, steal_ticks=delta[7] if len(delta) > 7 else None,
                             steal_fraction=delta[7]/total if len(delta) > 7 and total > 0 else None)
        result['guest_cpu_counters'] = rows
    else:
        result['guest_cpu_counters'] = None
    path = output/'host-contention.jsonl'
    samples = [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []
    observed = [row for row in samples if 'loadavg' in row]
    result['host_samples'] = len(observed)
    result['host_load1_max'] = max((float(row['loadavg'].split()[0]) for row in observed), default=None)
    delays = []
    if len(observed) >= 2:
        first, last = observed[0], observed[-1]
        result['host_window_seconds'] = (last['monotonic_ns']-first['monotonic_ns'])/1e9
        tids = {pin['tid'] for row in observed for pin in row['vcpus']}
        for tid in sorted(tids):
            # QEMU can exit before the final serial marker is delivered to
            # the host. Retain each thread's last readable sample and state
            # its exact covered span instead of discarding all earlier data.
            available = [(row, pin) for row in observed for pin in row['vcpus']
                         if pin['tid'] == tid and 'schedstat' in pin]
            if len(available) < 2:
                continue
            (begin, pin), (finish, final) = available[0], available[-1]
            deltas = [b-a for a, b in zip(pin['schedstat'], final['schedstat'])]
            delays.append(dict(vcpu=pin['vcpu'], tid=tid, runtime_ns=deltas[0],
                               runqueue_wait_ns=deltas[1], timeslices=deltas[2],
                               sampled_span_seconds=(finish['monotonic_ns']-begin['monotonic_ns'])/1e9,
                               first_sample_offset_seconds=(begin['monotonic_ns']-first['monotonic_ns'])/1e9,
                               last_sample_offset_seconds=(finish['monotonic_ns']-first['monotonic_ns'])/1e9,
                               final_window_sample_readable=finish is last))
    result['host_vcpu_scheduler_deltas'] = delays
    result['host_vcpu_runqueue_wait_ms'] = sum(row['runqueue_wait_ns'] for row in delays)/1e6 if delays else None
    return result


def execute(tree, output, image, config, seconds, files, script, sampled=False, timeout_seconds=None):
    """One guest, input recorder and CPU-pinning path for both control programs."""
    output.mkdir(parents=True, exist_ok=True)
    for marker, name in (('START', 'start'), ('END', 'end')):
        text = f'echo CASE_REALTIME_{marker} > /dev/console'
        script = script.replace(text, f'/bin/busybox cat /proc/stat > /output/contention-{name}.stat\n'+text)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (output/'launch.sh').write_text(script)
    boot_image = tree/'inputs'/(image+'.bzImage')
    boot_stat = boot_image.stat()
    (output/'configuration.json').write_text(json.dumps(dict(
        requested_rung=json.loads((tree/'inputs/measurement.json').read_text()).get('measurement_rung'),
        requested_kernel_config=(tree/'kernel.config').read_text(),
        selected_boot_image=dict(path=str(boot_image), bytes=boot_stat.st_size,
                                 mtime_ns=boot_stat.st_mtime_ns)), indent=2)+'\n')
    record_inputs(tree, output, config['host_cpus'], extra=(HERE/'config.json', Path(__file__), *files.values()))
    stop, started = threading.Event(), threading.Event()
    rips, pinned = [], []
    serial = bytearray()
    with tempfile.TemporaryDirectory(prefix='realtime-', dir='/var/tmp') as scratch:
        qmp = Path(scratch)/'qmp.sock'

        def serial_callback(process, data):
            if not pinned:
                pinned.extend(pin_vcpus(qmp, config['host_cpus']))
                (output/'pinning.json').write_text(json.dumps(pinned, indent=2)+'\n')
            serial.extend(data)
            if b'CASE_REALTIME_START' in serial:
                started.set()
            if b'CASE_REALTIME_END' in serial:
                stop.set()
            del serial[:-256]

        def sample():
            while not stop.is_set() and not started.wait(.1):
                pass
            if not stop.is_set():
                sample_rips(qmp, seconds*100, 0, rips, stop, interval=.01)

        def observe_host():
            while not started.wait(.1):
                if stop.is_set():
                    return
            with (output/'host-contention.jsonl').open('w') as stream:
                index = 0
                while True:
                    try:
                        row = host_snapshot(pinned, include_processes=index % 5 == 0 or stop.is_set())
                    except Exception as error:
                        row = dict(wall_ns=time.time_ns(), observation_error=str(error))
                    stream.write(json.dumps(row)+'\n');stream.flush()
                    if stop.is_set():
                        break
                    stop.wait(1)
                    index += 1

        worker = threading.Thread(target=sample) if sampled else None
        observer = threading.Thread(target=observe_host)
        observer.start()
        if worker:
            worker.start()
        try:
            guest(Path(scratch), output, tree/'inputs'/(image+'.bzImage'), files,
                  script, 'run', cpus=config['threads'], memory_mib=config['guest_memory_mib'],
                  extra_qemu_args=('-qmp', f'unix:{qmp},server=on,wait=off'),
                  timeout_seconds=timeout_seconds or seconds+180,
                  retire_staging=True, on_serial=serial_callback)
        finally:
            stop.set()
            if worker:
                worker.join()
            observer.join()
    (output/'contention.json').write_text(json.dumps(contention_metrics(output), indent=2)+'\n')
    return rips


def collect(tree, applications, output, image, config, seconds, sampled=False, tools_only=False, postgres_integrity=False, traced=False):
    output.mkdir(parents=True, exist_ok=True)
    files = {} if tools_only else application_files(applications, ('database',), 'postgres',
                                postgres_tools=('pg_amcheck',) if postgres_integrity else ())
    for name in ('cyclictest', 'stress-ng'):
        binary = applications/name
        require_static_binary(binary)
        files['usr/local/bin/'+name] = binary
    script = launch(config, seconds, tools_only, postgres_integrity, traced)
    rips = execute(tree, output, image, config, seconds, files, script, sampled,
                   timeout_seconds=30 if tools_only else None)
    run = output/'run'
    for name in ('cyclic', 'stress'):
        if read(run, name+'.rc').strip() != '0':
            raise RuntimeError(name+' failed; retained output: '+str(run))
    result = cyclic_result(read(run, 'cyclic.json'))
    scale = .001 if result['resolution_in_ns'] else 1
    threads = list(result['thread'].values())
    averages = [row['avg']*scale if row['avg'] is not None else None for row in threads]
    metrics = dict(image=image, sampled=sampled, tools_only=tools_only, requested_duration_seconds=seconds,
                   max_latency_us=max(row['max'] for row in threads)*scale,
                   min_cycles=min(row['cycles'] for row in threads),
                   avg_latency_us=statistics.mean(averages) if all(value is not None for value in averages) else None,
                   thread_averages_us=averages, thread_cycles=[row['cycles'] for row in threads],
                   raw=str(output))
    metrics['contention'] = json.loads((output/'contention.json').read_text())
    if tools_only:
        metrics['requested_cycles'] = seconds*1000000//config['period_us']
        metrics['completed_requested_cycles'] = metrics['min_cycles'] >= metrics['requested_cycles']
        metrics['diagnostic_stop_issued'] = (run/'diagnostic-stop.stderr.gz').is_file()
    else:
        database = parse(run, ('database',), 'postgres')
        metrics['postgres_tps'] = database['postgres.transactions']['value']
        metrics['postgres_p99_ms'] = database['postgres.p99']['value']
        if postgres_integrity:
            metrics['postgres_integrity_rc'] = int(read(run, 'database-integrity.rc'))
    if traced:
        context = wakeup_context(captured_path(run, 'latency'), 'cyclictest', priority=99-config['priority'])
        (output/'latency-context.json').write_text(json.dumps(context, indent=2)+'\n')
        metrics.update(instrumented_trace=True, trace_streamed=True, trace_stop_threshold_us=10000,
                       trace_reader_rc=int(read(run, 'latency.trace-reader.rc')),
                       trace_stop_triggered=bool(context['overrun_markers']),
                       trace_marker_latencies_us=[row['latency_us'] for row in context['overrun_markers']])
    (output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    if postgres_integrity and metrics['postgres_integrity_rc']:
        raise RuntimeError('PostgreSQL integrity diagnostic failed; retained output: '+str(run))
    if sampled:
        kallsyms = output/'kallsyms'
        kallsyms.write_text(read(run, 'kallsyms'))
        (output/'rips.txt').write_text(''.join(f'{rip:x}\n' for rip in rips))
        counts = symbolize(kallsyms=kallsyms, vmlinux=None, rips=rips)
        with (output/'paths.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('symbol', 'samples'))
            writer.writerows(counts.most_common())
    return metrics


def ros2_metrics(output, image):
    """Read standard ROS tool outputs without replaying the guest workload."""
    run = output/'run'
    statuses = {}
    for name in ('spawner', 'controller-manager', 'robot-description', 'controllers', 'command', 'position'):
        path = run/(name+'.rc.gz')
        statuses[name] = int(read(run, name+'.rc')) if path.is_file() else None
    metrics = dict(image=image, workload='ros2_control', simulated_hardware=True,
                   requested_update_rate_hz=1000, statuses=statuses, raw=str(output))
    if (run/'controllers.txt.gz').is_file():
        metrics['controllers'] = {fields[0]: fields[-1] for line in read(run, 'controllers.txt').splitlines()
                                  if len(fields := line.split()) >= 3}
    if (run/'position.txt.gz').is_file():
        text = read(run, 'position.txt')
        for line in text.splitlines():
            if line.startswith('array('):
                call = ast.parse(line, mode='eval').body
                metrics['observed_joint_positions'] = ast.literal_eval(call.args[1])
        lost = re.findall(r'total count:\s*(\d+)', text)
        metrics['reported_lost_state_messages'] = max(map(int, lost), default=0)
    if (run/'frequency.txt.gz').is_file():
        text = read(run, 'frequency.txt')
        metrics['reported_joint_state_rates_hz'] = list(map(float, re.findall(r'average rate:\s*([\d.]+)', text)))
        gaps = re.findall(r'max:\s*([\d.]+)s', text)
        metrics['max_reported_state_delivery_gap_ms'] = 1000*max(map(float, gaps)) if gaps else None
    text = read(run, 'controller-manager.txt')
    periods = re.findall(r'loop took ([\d.]+) ms', text)
    metrics['max_logged_overrun_loop_ms'] = max(map(float, periods), default=None)
    metrics['interfering_load'] = (run/'database-client.rc.gz').is_file()
    if metrics['interfering_load']:
        for name in ('database-client', 'stress'):
            statuses[name] = int(read(run, name+'.rc'))
        database = parse(run, ('database',), 'postgres')
        metrics['postgres_tps'] = database['postgres.transactions']['value']
        metrics['postgres_p99_ms'] = database['postgres.p99']['value']
        metrics['requested_duration_seconds'] = int(read(run, 'ros2-load-duration'))
    return metrics


def collect_ros2(tree, applications, output, image, config, interference=False):
    output.mkdir(parents=True, exist_ok=True)
    files = ros2_runtime_files(applications)
    if interference:
        files.update(application_files(applications, ('database',), 'postgres'))
        files['usr/local/bin/stress-ng'] = applications/'stress-ng'
    libraries = output/'library-path'
    libraries.write_text(runtime_library_path(files)+'\n')
    files['ros2-library-path'] = libraries
    files['control-system.urdf'] = HERE/'control-system.urdf'
    files['ros2-control.yaml'] = HERE/'ros2-control.yaml'
    script = SETUP + '''
export PATH=/opt/ros/kilted/bin:/usr/local/bin:/usr/bin:/bin
export PYTHONHOME=/usr
export PYTHONPATH=/opt/ros/kilted/lib/python3.12/site-packages:/usr/lib/python3/dist-packages
export LD_LIBRARY_PATH="$(/bin/busybox cat /ros2-library-path)"
export AMENT_PREFIX_PATH=/opt/ros/kilted
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export ROS_DOMAIN_ID=56
export ROS_LOG_DIR=/output/ros-logs
/bin/busybox ln -s python3.12 /usr/bin/python3
echo '127.0.0.1 localhost' > /etc/hosts
ulimit -l unlimited
set +e
/opt/ros/kilted/lib/robot_state_publisher/robot_state_publisher --ros-args -p robot_description:="$(/bin/busybox cat /control-system.urdf)" > /output/robot-description.txt 2>&1 &
publisher_pid=$!
/opt/ros/kilted/lib/controller_manager/ros2_control_node --ros-args --params-file /ros2-control.yaml > /output/controller-manager.txt 2>&1 &
manager_pid=$!
/usr/bin/python3.12 /opt/ros/kilted/lib/controller_manager/spawner joint_state_broadcaster forward_position_controller -c /controller_manager --controller-manager-timeout 10 --switch-timeout 5 > /output/spawner.txt 2>&1
spawner_status=$?
echo "$spawner_status" > /output/spawner.rc
if [ "$spawner_status" -eq 0 ]; then
 echo CASE_REALTIME_START > /dev/console
 /bin/busybox timeout 12 ros2 control list_controllers -c /controller_manager > /output/controllers.txt 2>/output/controllers.stderr
 echo $? > /output/controllers.rc
 /bin/busybox timeout 12 ros2 topic pub --once /forward_position_controller/commands std_msgs/msg/Float64MultiArray '{data: [1.0]}' > /output/command.txt 2>/output/command.stderr
 echo $? > /output/command.rc
 /bin/busybox timeout 12 ros2 topic echo --once /joint_states --field position > /output/position.txt 2>/output/position.stderr
 echo $? > /output/position.rc
 /bin/busybox timeout -s INT 4 ros2 topic hz /joint_states > /output/frequency.txt 2>/output/frequency.stderr
 echo CASE_REALTIME_END > /dev/console
fi
echo "ROS shutdown PIDs: $manager_pid $publisher_pid" > /dev/console
kill -INT "$manager_pid" "$publisher_pid" 2>/output/shutdown.stderr
wait "$manager_pid"
echo $? > /output/controller-manager.rc
wait "$publisher_pid"
echo $? > /output/robot-description.rc
echo done > /output/done
'''
    if interference:
        seconds = 10
        database = application_launch(('database',), 'postgres', config['warmup_seconds'], seconds, 1000000)[len(SETUP):]
        timed = next(line for line in database.splitlines()
                     if line.startswith('pgbench ') and '/output/database.txt' in line)
        prepare, finish = database.split(timed, 1)
        finish = finish.replace('\necho done > /output/done\ndmesg > /output/dmesg\n', '')
        load = prepare + f'''
echo {seconds} > /output/ros2-load-duration
stress-ng --cpu {config['stress_cpu_workers']} --vm {config['stress_vm_workers']} --vm-bytes {config['stress_vm_bytes']} --vm-keep --timeout {seconds+5}s --metrics-brief --verify > /output/stress.txt 2>/output/stress.stderr &
stress_pid=$!
{timed} &
database_pid=$!
'''
        end = '''wait "$database_pid"
echo $? > /output/database-client.rc
wait "$stress_pid"
echo $? > /output/stress.rc
'''+finish
        script = script.replace(' echo CASE_REALTIME_START', load+'\n echo CASE_REALTIME_START')
        script = script.replace(' echo CASE_REALTIME_END', end+'\n echo CASE_REALTIME_END')
    execute(tree, output, image, config, 2, files, script, timeout_seconds=90)
    metrics = ros2_metrics(output, image)
    metrics['contention'] = json.loads((output/'contention.json').read_text())
    (output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    if any(status != 0 for status in metrics['statuses'].values()):
        raise RuntimeError('ROS 2 startup/dataflow failed: '+str(metrics['statuses']))
    return metrics


def report(raw, output):
    """Export an existing cohort's observations without booting another guest."""
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for arm in sorted(raw.glob('[0-9][0-9]-*')):
        metrics = json.loads((arm/'metrics.json').read_text())
        configuration = json.loads((arm/'configuration.json').read_text())
        settings = dict(line.split('=', 1) for line in
                        configuration['requested_kernel_config'].splitlines()
                        if line.startswith('CONFIG_') and '=' in line)
        boot = configuration['selected_boot_image']
        pins = json.loads((arm/'pinning.json').read_text())
        contention = metrics.get('contention', {})
        rows.append(dict(cycle=int(arm.name.split('-', 1)[0]), image=metrics['image'],
                         requested_seconds=metrics['requested_duration_seconds'],
                         minimum_thread_cycles=metrics['min_cycles'],
                         mean_thread_average_us=metrics['avg_latency_us'],
                         observed_max_latency_us=metrics['max_latency_us'],
                         postgres_tps=metrics['postgres_tps'], postgres_p99_ms=metrics['postgres_p99_ms'],
                         image_bytes=boot['bytes'], image_mtime_ns=boot['mtime_ns'],
                         requested_hz=settings.get('CONFIG_HZ'),
                         requested_high_res_timers=settings.get('CONFIG_HIGH_RES_TIMERS'),
                         requested_preempt_lazy=settings.get('CONFIG_PREEMPT_LAZY'),
                         actual_vcpu_host_cpus=json.dumps([pin['host_cpus'] for pin in pins]),
                         guest_steal_fraction=(contention.get('guest_cpu_counters') or {}).get('cpu', {}).get('steal_fraction'),
                         host_load1_max=contention.get('host_load1_max'),
                         host_vcpu_runqueue_wait_ms=contention.get('host_vcpu_runqueue_wait_ms'),
                         raw=str(arm)))
    with (output/'arms.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for name in ('pairs.csv', 'summary.json'):
        (output/name).write_text((raw/name).read_text())
    print(json.dumps(dict(report=str(output), arms=len(rows), guest_execution='retained cohort only')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--applications', type=Path, default=Path('/workspaces/store/apps/static'))
    parser.add_argument('--run', required=True)
    parser.add_argument('--pilot-image', choices=('native', 'aot'), default='native')
    parser.add_argument('--pilot-sample', action='store_true')
    parser.add_argument('--report-output', type=Path)
    parser.add_argument('phase', choices=('pilot', 'contention-pilot', 'contention-report', 'tools-pilot', 'integrity-pilot', 'ros2-pilot', 'ros2-load-pilot', 'ros2-report', 'pairs', 'attribute', 'trace', 'trace-report', 'report'))
    args = parser.parse_args()
    raw = args.tree/'raw/realtime'/args.run
    config_path = raw/'config.json' if args.phase in ('trace-report', 'ros2-report', 'contention-report', 'report') else HERE/'config.json'
    config = json.loads(config_path.read_text())
    if args.phase == 'report':
        report(raw, args.report_output or raw/'report')
        return
    if args.phase == 'ros2-report':
        print(json.dumps(ros2_metrics(raw/('pilot-'+args.pilot_image), args.pilot_image)))
        return
    if args.phase == 'contention-report':
        print(json.dumps(contention_metrics(raw/('pilot-'+args.pilot_image)), indent=2))
        return
    if args.phase == 'trace-report':
        print(json.dumps(wakeup_context(captured_path(raw/('00-'+args.pilot_image)/'run', 'latency'),
                                       'cyclictest', priority=99-config['priority'])))
        return
    os.sched_setaffinity(0, set(config['host_cpus']))
    raw.mkdir(parents=True, exist_ok=True)
    (raw/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    if args.phase == 'contention-pilot':
        output = raw/('pilot-'+args.pilot_image)
        execute(args.tree, output, args.pilot_image, config, 2, {}, '''set -e
echo CASE_REALTIME_START > /dev/console
/bin/busybox sleep 2
echo CASE_REALTIME_END > /dev/console
''', timeout_seconds=90)
        print((output/'contention.json').read_text())
        return
    if args.phase in ('ros2-pilot', 'ros2-load-pilot'):
        print(json.dumps(collect_ros2(args.tree, args.applications, raw/('pilot-'+args.pilot_image), args.pilot_image, config,
                                     interference=args.phase == 'ros2-load-pilot')))
        return
    if args.phase in ('pilot', 'tools-pilot', 'integrity-pilot'):
        print(json.dumps(collect(args.tree, args.applications, raw/('pilot-'+args.pilot_image), args.pilot_image, config, 2,
                                 sampled=args.pilot_sample, tools_only=args.phase == 'tools-pilot',
                                 postgres_integrity=args.phase == 'integrity-pilot')))
        return
    rows = []
    for cycle in range(config['pairs'] if args.phase == 'pairs' else 1):
        arms = ('native', 'aot') if cycle % 2 == 0 else ('aot', 'native')
        pair = {}
        for image in arms:
            pair[image] = collect(args.tree, args.applications, raw/f'{cycle:02d}-{image}',
                                  image, config, config['duration_seconds'], args.phase == 'attribute',
                                  traced=args.phase == 'trace')
        rows.append(dict(cycle=cycle, native_max_us=pair['native']['max_latency_us'],
                         aot_max_us=pair['aot']['max_latency_us'],
                         gap_us=pair['aot']['max_latency_us']-pair['native']['max_latency_us'],
                         ratio=pair['aot']['max_latency_us']/pair['native']['max_latency_us'],
                         postgres_cost_ratio=pair['native']['postgres_tps']/pair['aot']['postgres_tps'],
                         **{image+'_'+field: pair[image]['contention'].get(field)
                            for image in arms for field in ('host_load1_max', 'host_vcpu_runqueue_wait_ms')},
                         **{image+'_guest_steal_fraction': (pair[image]['contention'].get('guest_cpu_counters') or {}).get('cpu', {}).get('steal_fraction')
                            for image in arms}))
        with (raw/'pairs.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    summary = dict(pairs=len(rows), instrumented=args.phase in ('attribute', 'trace'),
                   median_paired_max_ratio=statistics.median(row['ratio'] for row in rows),
                   median_paired_gap_us=statistics.median(row['gap_us'] for row in rows),
                   median_postgres_cost_ratio=statistics.median(row['postgres_cost_ratio'] for row in rows),
                   native_worst_us=max(row['native_max_us'] for row in rows),
                   aot_worst_us=max(row['aot_max_us'] for row in rows))
    if args.phase == 'trace':
        summary.update(trace_stop_threshold_us=10000,
                       scope='separate event-traced diagnostic; control may stop on the first threshold crossing')
    (raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
