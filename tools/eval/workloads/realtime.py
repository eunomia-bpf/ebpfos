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
import resource
import shlex
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from collections import Counter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.workloads.applications import SETUP, application_files, application_launch, parse, require_static_binary, ros2_runtime_files, runtime_library_path
from tools.eval.workloads.attribution import record_inputs
from tools.eval.workloads import realtime_diagnostic as diagnostic
from tools.kvm_guest import guest
from tools.kvm_guest.memory import pin_vcpus
from tools.kvm_guest.rip_sampler import sample_rips, symbolize
from tools.common import write_csv_stream
from runtime.measure.host_contention import (host_snapshot, cpu_counters, contention_metrics,
    observe_host, HostSchedulingTrace, host_scheduler_metrics, PerfGuestTrace)
from runtime.measure.native_trace import capture_start, capture_end, captured_path, wakeup_context

HERE = ROOT/'experiments/perf/realtime'

SAMPLE_INTERVAL = 0.1

def loop_binding(config):
    """Use one prepared version for the loop process or the shared control."""
    if not config.get('loop_package'):
        return None
    from tools.toolchain import HOME
    package = Path(config['loop_package'])
    files = {'rt-version/'+name:Path(source) for name,source in
             json.loads((package/'files.json').read_text()).items()}
    files['usr/local/bin/image-link'] = HOME/'llvm-bpf/bin/image-link'
    native = config.get('loop_native_functions')
    if native:
        # Entries named here stay Native: the plan marks them table-only (loaded
        # for operations tables, not linked as function entries); every other
        # entry, object and the retained version are the package's own.
        kept = [line+'\t0\ttable' if len(line.split('\t')) == 5 and
                (line.split('\t')[1] in native or line.split('\t')[2] in native) else line
                for line in (package/'image.tsv').read_text().splitlines()]
        filtered = Path(tempfile.mkdtemp(prefix='loop-plan-'))/'image.tsv'
        filtered.write_text('\n'.join(kept)+'\n')
        files['rt-version/image.tsv'] = filtered
    retained_prefix=''
    if config.get('retain_loop_version'):
        from tools.eval.workloads.applications import runtime_dependencies
        files['segment-control.py']=ROOT/'tools/eval/composition/controller.py'
        files['libcomponent.so']=HOME/'llvm-bpf/bin/libcomponent.so'
        files['usr/local/bin/bpftool']=Path(config['tree'])/'build/tools/bpf/bpftool/bpftool'
        files.update(runtime_dependencies({name:files[name] for name in
            ('libcomponent.so','usr/local/bin/bpftool','usr/local/bin/image-link')},()))
        retained_prefix=('/usr/bin/python3.12 /segment-control.py --library /libcomponent.so '
            '--retained-version '+shlex.quote(str(package))+
            ' --retention-result /output/retained-loop-version.json --retained-command ')
    return dict(loader='/usr/local/bin/image-link', plan='/rt-version/image.tsv', retained_prefix=retained_prefix,
                files=files, mode=config.get('loop_mode', 'process'))


def bound_loop_command(command, bind):
    scope = '--process-tree $$ ' if bind.get('mode', 'process') == 'process' else ''
    return '/bin/busybox sh -c '+shlex.quote('exec '+bind['loader']+
        ' --result /output/publication.json --jit-metadata '+scope+
        bind['plan']+' -- '+bind.get('retained_prefix','')+command)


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
            stack_events=('sched/sched_wakeup',), stream_prefix='latency', parallel=True)
        before = before.replace('echo CASE_REALTIME_START', prepare_trace+'echo CASE_REALTIME_START')
        before = before.replace('--histogram=10000', '--histogram=10000 --breaktrace=10000 --tracemark')
        after = after.replace('echo $? > /output/cyclic.rc',
                              'echo $? > /output/cyclic.rc\n'+capture_end('latency', streamed=True, parallel=True))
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
        return SETUP.replace('/bin/busybox ip link set lo up\n', '') + before + after + '\necho done > /output/done\n'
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


def execute(tree, output, image, config, seconds, files, script, sampled=False, timeout_seconds=None,
            host_scheduler_trace=False, serial_observer=None, sample_interval=.01):
    """One guest, input recorder and CPU-pinning path for both control programs."""
    output.mkdir(parents=True, exist_ok=True)
    from tools.eval.workloads.applications import observed_launch, measurement_files
    files.update(measurement_files(tree,output))
    script = observed_launch(script)
    perf=PerfGuestTrace(output,config['perf_guest'],config.get('perf_library_path'),config.get('perf_guest_mode','cycles')) if config.get('perf_guest') else None
    if perf:
        script=script.replace('echo CASE_REALTIME_START > /dev/console',
            '/bin/busybox cat /proc/kallsyms > /output/perf-kallsyms\necho CASE_REALTIME_START > /dev/console')
    for marker, name in (('START', 'start'), ('END', 'end')):
        text = f'echo CASE_REALTIME_{marker} > /dev/console'
        script = script.replace(text, f'/bin/busybox cat /proc/stat > /output/contention-{name}.stat\n'+text)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (output/'launch.sh').write_text(script)
    boot_image = Path(config['boot_image']) if config.get('boot_image') else tree/'inputs'/(image+'.bzImage')
    boot_stat = boot_image.stat()
    (output/'configuration.json').write_text(json.dumps(dict(
        requested_rung=json.loads((tree/'inputs/measurement.json').read_text()).get('measurement_rung'),
        requested_kernel_config=(tree/'kernel.config').read_text(),
        selected_boot_image=dict(path=str(boot_image), bytes=boot_stat.st_size,
                                 mtime_ns=boot_stat.st_mtime_ns)), indent=2)+'\n')
    record_inputs(tree, output, config['host_cpus'], extra=(HERE/'config.json', Path(__file__), boot_image, *files.values()))
    stop, started = threading.Event(), threading.Event()
    rips, pinned = [], []
    publication_rips,publication_records,publication_errors=[],[],{}
    publication_worker=None;publication_lines=bytearray()
    serial = bytearray()
    scheduler = HostSchedulingTrace(output, config['host_cpus']) if host_scheduler_trace else None
    with tempfile.TemporaryDirectory(prefix='realtime-', dir='/var/tmp') as scratch, ExitStack() as captures:
        qmp = Path(scratch)/'qmp.sock'

        def serial_callback(process, data):
            nonlocal publication_worker
            if serial_observer:
                serial_observer(process,data)
            if config.get('publication_sample_last'):
                publication_lines.extend(data)
                while b'\n' in publication_lines:
                    line,_,rest=publication_lines.partition(b'\n');publication_lines[:]=rest
                    target=('jit\t'+config['publication_sample_last']+'\t').encode()
                    if publication_worker is None and line.startswith(target):
                        publication_worker=threading.Thread(target=sample_rips,
                            args=(qmp,20,2,publication_rips,stop),
                            kwargs=dict(interval=.1,records=publication_records,diagnostics=publication_errors))
                        publication_worker.start()
            if not pinned:
                pinned.extend(pin_vcpus(qmp, config['host_cpus']))
                (output/'pinning.json').write_text(json.dumps(pinned, indent=2)+'\n')
                if scheduler:
                    scheduler.pins(pinned)
            serial.extend(data)
            if b'CASE_REALTIME_START' in serial and not started.is_set():
                if perf:perf.start(pinned)
                if scheduler:
                    scheduler.workload_start()
                started.set()
            if b'CASE_REALTIME_END' in serial and not stop.is_set():
                if perf:perf.stop()
                if scheduler:
                    scheduler.mark('ebpfos_guest_END')
                stop.set()
            del serial[:-256]

        def sample():
            while not stop.is_set() and not started.wait(.1):
                pass
            if not stop.is_set():
                rounds = int((timeout_seconds or seconds+180)/sample_interval)
                sample_rips(qmp, rounds, 0, rips, stop, interval=sample_interval)


        worker = threading.Thread(target=sample) if sampled else None
        observer = threading.Thread(target=observe_host, args=(output, pinned, started, stop))
        if scheduler:
            captures.enter_context(scheduler)
        observer.start()
        if worker:
            worker.start()
        try:
            guest(Path(scratch), output, boot_image, files,
                  script, 'run', cpus=config['threads'], memory_mib=config['guest_memory_mib'], reserve_mib=config.get('reserve_mib',12*1024),
                  extra_qemu_args=('-qmp', f'unix:{qmp},server=on,wait=off',
                                   *config.get('extra_qemu_args',())),
                  timeout_seconds=timeout_seconds or seconds+180,
                  kernel_args=config.get('kernel_args', ''),
                  retire_staging=True, on_serial=serial_callback)
        finally:
            if perf:perf.stop()
            stop.set()
            if worker:
                worker.join()
            observer.join()
            if publication_worker:publication_worker.join()
            if config.get('publication_sample_last'):
                (output/'publication-samples.json').write_text(json.dumps(dict(rips=publication_rips,
                    records=publication_records,errors=publication_errors),indent=2)+'\n')
    if scheduler:
        host_scheduler_metrics(output)
    if perf:perf.report(tree/'inputs'/(image+'.vmlinux'),read(output/'run','perf-kallsyms'))
    (output/'contention.json').write_text(json.dumps(contention_metrics(output), indent=2)+'\n')
    return rips


def collect(tree, applications, output, image, config, seconds, sampled=False, tools_only=False, postgres_integrity=False, traced=False,
            host_scheduler_trace=False):
    output.mkdir(parents=True, exist_ok=True)
    files = {} if tools_only else application_files(applications, ('database',), 'postgres',
                                postgres_tools=('pg_amcheck',) if postgres_integrity else ())
    for name in ('cyclictest', 'stress-ng'):
        binary = applications/name
        require_static_binary(binary)
        files['usr/local/bin/'+name] = binary
    if traced:
        from tools.toolchain import path
        files['usr/local/bin/trace-drain'] = path('trace-drain')
        if host_scheduler_trace:
            files['usr/local/bin/trace-clock'] = path('trace-clock')
    script = launch(config, seconds, tools_only, postgres_integrity, traced)
    bind = loop_binding(config)
    if bind:
        files.update(bind['files'])
        line = next(line for line in script.splitlines() if line.startswith('cyclictest '))
        command, redirect = line.split(' > /output/cyclic.txt', 1)
        script = script.replace(line, bound_loop_command(command, bind)+' > /output/cyclic.txt'+redirect, 1)
    if traced and host_scheduler_trace:
        for label in ('START', 'END'):
            marker = f'echo CASE_REALTIME_{label} > /dev/console'
            bridge = (f'if /usr/local/bin/trace-clock {label} > /output/clock-{label}.txt '
                      f'2>/output/clock-{label}.stderr; then echo 0; else echo $?; fi '
                      f'> /output/clock-{label}.rc\n')
            if label == 'START':
                script = script.replace(marker, bridge+marker)
            else:
                # Keep the end bracket in the guest trace before capture_end
                # disables tracing; the observer itself is outside the load.
                script = script.replace(capture_end('latency', streamed=True, parallel=True),
                    bridge+capture_end('latency', streamed=True, parallel=True))
    rips = execute(tree, output, image, config, seconds, files, script, sampled,
                   timeout_seconds=30 if tools_only else None, host_scheduler_trace=host_scheduler_trace)
    run = output/'run'
    for name in ('cyclic', 'stress'):
        if read(run, name+'.rc').strip() != '0':
            raise RuntimeError(name+' failed; retained output: '+str(run))
    result = cyclic_result(read(run, 'cyclic.json'))
    scale = .001 if result['resolution_in_ns'] else 1
    threads = list(result['thread'].values())
    averages = [row['avg']*scale if row['avg'] is not None else None for row in threads]
    metrics = dict(image=image, sampled=sampled, tools_only=tools_only,
                   host_scheduler_instrumented=host_scheduler_trace, requested_duration_seconds=seconds,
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
    metrics['state_rate_observer_returncode'] = (int(read(run, 'frequency.rc'))
        if (run/'frequency.rc.gz').is_file() else None)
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
    # A publication child can exit before starting the controller. Preserve
    # that arm's missing statuses and publication receipt in the report.
    text = read(run, 'controller-manager.txt') if (run/'controller-manager.txt.gz').is_file() else ''
    periods = re.findall(r'loop took ([\d.]+) ms', text)
    metrics['max_logged_overrun_loop_ms'] = max(map(float, periods), default=None)
    metrics['interfering_load'] = (run/'database-client.rc.gz').is_file()
    if (run/'controller-statistics.jsonl.gz').exists():
        from tools.eval.workloads.ros2_statistics import summarize
        metrics['controller_statistics']=summarize(run/'controller-statistics.jsonl.gz')
    if metrics['interfering_load']:
        for name in ('database-client', 'stress'):
            statuses[name] = int(read(run, name+'.rc'))
        database = parse(run, ('database',), 'postgres')
        metrics['postgres_tps'] = database['postgres.transactions']['value']
        metrics['postgres_p99_ms'] = database['postgres.p99']['value']
        metrics['requested_duration_seconds'] = int(read(run, 'ros2-load-duration'))
    return metrics


def collect_ros2(tree, applications, output, image, config, interference=False, host_scheduler_trace=False,
                 bind=None, keep_failed=False, prepare_only=False, sampled=False, serial_observer=None):
    """One ROS 2 dataflow boot.

    `bind` runs the controller manager under a published kernel rule, so that
    node's calls take the selected body while the other nodes keep the
    image's own: `bind` holds the loader's guest path, the plan's guest path
    and the files to stage (`files`). The manager keeps one pid (a shell that
    execs the loader), so the shutdown below still reaches it.
    """
    output.mkdir(parents=True, exist_ok=True)
    files = ros2_runtime_files(applications)
    if interference:
        files.update(application_files(applications, ('database',), 'postgres'))
        files['usr/local/bin/stress-ng'] = applications/'stress-ng'
    if config.get('ros2_statistics'):files['ros2-statistics.py']=Path(__file__).with_name('ros2_statistics.py')
    libraries = output/'library-path'
    libraries.write_text(runtime_library_path(files)+'\n')
    files['ros2-library-path'] = libraries
    files['control-system.urdf'] = HERE/'control-system.urdf'
    files['ros2-control.yaml'] = HERE/'ros2-control.yaml'
    manager = '/opt/ros/kilted/lib/controller_manager/ros2_control_node --ros-args --params-file /ros2-control.yaml'
    bind = bind or loop_binding(config)
    launcher=diagnostic.manager_launcher() if config.get('ros2_diagnostic') else ''
    manager='/bin/busybox sh -c '+shlex.quote(launcher+'echo ready > /output/manager-exec.ready; exec '+manager)
    if bind and bind.get('mode')!='workloads':
        files.update(bind['files'])
        manager = bound_loop_command(manager, bind)
    elif bind:files.update(bind['files'])
    # `settings` is a guest shell fragment the caller supplies for the
    # machine-value side of an arm (a sysctl write); empty for the dataflow's
    # own runs, which reproduces its bytes.
    script = SETUP + config.get('settings', '') + '''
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
@MANAGER@ > /output/controller-manager.txt 2>&1 &
manager_pid=$!
/bin/busybox tail -f /output/controller-manager.txt > /dev/console &
startup_log_pid=$!
while [ ! -e /output/manager-exec.ready ] && kill -0 "$manager_pid" 2>/dev/null; do
 /bin/busybox sleep 0.1
done
kill "$startup_log_pid" 2>/dev/null
/usr/bin/python3.12 /opt/ros/kilted/lib/controller_manager/spawner joint_state_broadcaster forward_position_controller -c /controller_manager --controller-manager-timeout 10 --switch-timeout 5 > /output/spawner.txt 2>&1
spawner_status=$?
echo "$spawner_status" > /output/spawner.rc
if [ "$spawner_status" -eq 0 ]; then
 echo CASE_REALTIME_START > /dev/console
 # The active-controller list is a diagnostic probe, so a slow service call
 # must not end the arm. Job 1722 (control, host loadavg 9.86-10.43) had the
 # 12 s wrapper kill `list_controllers` (rc 143); `ros2_metrics` then read an
 # empty controllers.txt, recorded no active set, and the harness raised on
 # that status although the dataflow itself was intact (spawner, manager,
 # command, position all 0; the joint reached 1.0; 20431 statistics
 # messages with closed marks). Retry the probe instead of failing the run.
 attempt=1
 while [ "$attempt" -le 3 ]; do
  /bin/busybox timeout 20 ros2 control list_controllers -c /controller_manager > /output/controllers.txt 2>/output/controllers.stderr
  controllers_status=$?
  [ "$controllers_status" -eq 0 ] && break
  echo "list_controllers attempt $attempt rc $controllers_status" > /dev/console
  attempt=$((attempt+1))
  /bin/busybox sleep 1
 done
 echo "$controllers_status" > /output/controllers.rc
 /bin/busybox timeout 12 ros2 topic pub --once /forward_position_controller/commands std_msgs/msg/Float64MultiArray '{data: [1.0]}' > /output/command.txt 2>/output/command.stderr
 echo $? > /output/command.rc
 /bin/busybox timeout 12 ros2 topic echo --once /joint_states sensor_msgs/msg/JointState --field position > /output/position.txt 2>/output/position.stderr
 echo $? > /output/position.rc
 /bin/busybox timeout -s INT 4 ros2 topic hz /joint_states > /output/frequency.txt 2>/output/frequency.stderr
 echo $? > /output/frequency.rc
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
    if config.get('ros2_diagnostic'):
        files.update(diagnostic.files(output))
        script = script.replace(' echo CASE_REALTIME_START', diagnostic.begin()+'\n echo CASE_REALTIME_START', 1)
    script = script.replace('@MANAGER@', manager)
    if config.get('ros2_statistics'):
        script=script.replace('ulimit -l unlimited\n','ulimit -l unlimited\n'+
            '/usr/bin/python3.12 /ros2-statistics.py --out /output/controller-statistics.jsonl > /output/statistics.stdout 2>/output/statistics.stderr &\nstatistics_pid=$!\n')
        script=script.replace('echo done > /output/done',
            'kill -INT "$statistics_pid"\nwait "$statistics_pid"\necho $? > /output/statistics.rc\necho done > /output/done')
        script=script.replace(' echo CASE_REALTIME_START',' kill -USR1 "$statistics_pid"\n echo CASE_REALTIME_START')
        script=script.replace(' echo CASE_REALTIME_END',' kill -USR2 "$statistics_pid"\n echo CASE_REALTIME_END')
    if config.get('ros2_diagnostic'):
        script = script.replace(' echo CASE_REALTIME_END', diagnostic.end()+'\n echo CASE_REALTIME_END', 1)
    if config.get('publication_diagnostic') and bind:
        plan=Path(json.loads((Path(config['loop_package'])/'files.json').read_text())['image.tsv'])
        config=dict(config,publication_sample_last=plan.read_text().splitlines()[0].split('\t')[1])
    witness=config.get('witness_function')
    if witness:
        from importlib import import_module
        case=import_module('tools.eval.workloads.application_cases')
        begin=case.JIT_BEGIN.replace('@WITNESS_FUNCTION@',shlex.quote(witness)).replace(
            '/output/database.txt','/output/controller-manager.txt')
        script=script.replace(' echo CASE_REALTIME_START',begin+'\n echo CASE_REALTIME_START')
        script=script.replace(' echo CASE_REALTIME_END',' echo CASE_REALTIME_END\n'+case.JIT_END)
    if bind and bind.get('mode')=='workloads':
        # One shared configuration for every measured application. The
        # publisher stays outside that cgroup, so cold publication does not
        # rewrite the scheduler executing its own text-patch scan.
        child=output/'shared-workload.sh'
        child.write_text('echo 0 > /sys/fs/cgroup/realtime-shared/cgroup.procs\n'+script)
        files[child.name]=child
        script=SETUP+'''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir -p /sys/fs/cgroup/realtime-shared
'''+bind['loader']+' --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/realtime-shared '+bind['plan']+' -- '+bind.get('retained_prefix','')+'/bin/busybox sh /shared-workload.sh\n'
    if bind:
        from runtime.measure.host_contention import loader_progress_script
        script=script.replace(SETUP,SETUP+loader_progress_script(
            '[ ! -e /output/manager-exec.ready ]','ROS2_LOADER_STAT'),1)
    holder=config.get('map_create_packages',{}).get(image,config.get('map_create_package'))
    if holder:
        from importlib import import_module
        from types import SimpleNamespace
        case=import_module('tools.eval.workloads.application_cases')
        script=case.with_map_create_version(SimpleNamespace(map_create_package=Path(holder)),
                                             output,files,script)
    bootstrap = config.get('bootstrap_package')
    if bootstrap:
        from importlib import import_module
        from types import SimpleNamespace
        case = import_module('tools.eval.workloads.application_cases')
        script = case.with_map_create_version(SimpleNamespace(map_create_package=Path(bootstrap)),
                                             output, files, script, name='bootstrap',keep_published=True)
    if config.get('page_lifecycle_ring'):
        # Untimed lifecycle component: keep printk's own record sequence even
        # when an oops prevents the ordinary final /output export.
        stream = '/bin/busybox cat /dev/kmsg | /bin/busybox tee /output/ptview-kmsg > /dev/console &\n'
        if config['page_lifecycle_ring'] == 'perf':
            import inspect
            from importlib import import_module
            observer = import_module('tools.eval.composition.realtime_diagnostic')
            helper = output/'pcp-head-watch.py'
            helper.write_text(inspect.getsource(observer.guest_head_watch)+
                              '\nguest_head_watch('+repr(config.get('pcp_watch_seeds', []))+', refill='+
                              repr(config.get('pcp_watch_refill', False))+')\n')
            files[helper.name] = helper
            stream = '/usr/bin/python3.12 /pcp-head-watch.py > /dev/console 2>&1 &\n'+stream
        script = SETUP + stream + script.removeprefix(SETUP)
        # image-link joins its child before exec, so trace before that fork.
        # The diagnostic's virtserialport retains raw events without UART load.
        from runtime.measure.native_trace import capture_start, capture_end
        events = ('kmem/mm_page_alloc', 'kmem/mm_page_free',
                  'kmem/mm_page_free_batched', 'kmem/mm_page_alloc_zone_locked',
                  'kmem/mm_page_pcpu_drain')
        trace = ('printf "PTVIEW_TRACE_PORT\\n" > /dev/vport0p1\n'
                 'echo "PTVIEW_TRACE_PORT_RC $?" > /dev/console\n')
        trace += capture_start(())
        trace += (
            'echo \'p:ptview_life _printk fmt=+0($arg1):string pfn=$arg2:u64 page=$arg3:x64 cpu=$arg4:u32 owner=$arg5:x64\' >> "$trace_root/kprobe_events"\n'
            'life_probe_rc=$?\n'
            'echo "PTVIEW_TRACE_LIFE_PROBE_RC $life_probe_rc" > /dev/console\n'
            '/bin/busybox cat "$trace_root/error_log" > /output/ptview-life-arg-error\n'
            'printf "PTVIEW_LIFE_ARG_ERROR_BEGIN\\n" > /dev/vport0p1\n'
            '/bin/busybox cat /output/ptview-life-arg-error > /dev/vport0p1\n'
            'printf "PTVIEW_LIFE_ARG_ERROR_END\\n" > /dev/vport0p1\n'
            'if [ "$life_probe_rc" -ne 0 ]; then\n'
            'echo \'p:ptview_life _printk fmt=+0(%di):string pfn=%si:u64 page=%dx:x64 cpu=%cx:u32 owner=%r8:x64\' >> "$trace_root/kprobe_events"\n'
            'echo "PTVIEW_TRACE_LIFE_REGISTER_RC $?" > /dev/console\n'
            'fi\n'
            '/bin/busybox cat "$trace_root/error_log" > /output/ptview-life-register-error\n'
            'printf "PTVIEW_LIFE_REGISTER_ERROR_BEGIN\\n" > /dev/vport0p1\n'
            '/bin/busybox cat /output/ptview-life-register-error > /dev/vport0p1\n'
            'printf "PTVIEW_LIFE_REGISTER_ERROR_END\\n" > /dev/vport0p1\n'
            'echo \'fmt ~ "*PTVIEW *"\' > "$trace_root/events/kprobes/ptview_life/filter"\n'
            'echo "PTVIEW_TRACE_LIFE_FILTER_RC $?" > /dev/console\n'
            'echo 1 > "$trace_root/events/kprobes/ptview_life/enable"\n'
            'echo "PTVIEW_TRACE_LIFE_ENABLE_RC $?" > /dev/console\n'
        )
        # Frozen Native list mutations, before and after each pointer update.
        # Begin before scoped loading so a later root's first removal is retained.
        # These observations do not participate in loading or publication.
        mutations = (
            ('pcp_unlink_before', '__rmqueue_pcplist+0x7eb',
             'page=%ax:x64 node=%cx:x64 next=%dx:x64 prev=%si:x64 head=%r13:x64 first=+0(%r13):x64 last=+8(%r13):x64'),
            ('pcp_unlink_after', '__rmqueue_pcplist+0x7fd',
             'page=%ax:x64 node=%cx:x64 head=%r13:x64 first=+0(%r13):x64 last=+8(%r13):x64'),
            ('pcp_bulk_before', '__rmqueue_pcplist+0x6e9',
             'page=%di:x64 head=%r12:x64 first=+0(%r12):x64 last=+8(%r12):x64'),
            ('pcp_bulk_after', '__rmqueue_pcplist+0x702',
             'page=%di:x64 head=%r12:x64 first=+0(%r12):x64 last=+8(%r12):x64'),
            ('pcp_free_before', 'free_frozen_page_commit+0x55',
             'page=%dx:x64 head=%di:x64 first=%r10:x64 last=+8(%di):x64'),
            ('pcp_free_after', 'free_frozen_page_commit+0x64',
             'page=%dx:x64 head=%di:x64 first=+0(%di):x64 last=+8(%di):x64'),
        )
        for name, point, fields in mutations:
            trace += ("echo 'p:"+name+' '+point+' '+fields+"' >> \"$trace_root/kprobe_events\"\n"
                      'echo "PTVIEW_TRACE_MUTATION_PROBE_RC '+name+' $?" > /dev/console\n'
                      'echo 1 > "$trace_root/events/kprobes/'+name+'/enable"\n'
                      'echo "PTVIEW_TRACE_MUTATION_ENABLE_RC '+name+' $?" > /dev/console\n')
        trace += ('printf "PTVIEW_MUTATION_ERROR_BEGIN\\n" > /dev/vport0p1\n'
                  '/bin/busybox cat "$trace_root/error_log" > /dev/vport0p1\n'
                  'printf "PTVIEW_MUTATION_ERROR_END\\n" > /dev/vport0p1\n')
        # Activate page records when the original scoped publication returns,
        # after component loading and before its child joins the cgroup.
        trace += ('echo \'r:ptview_publish bpf_kernel_rule_link_create retval=$retval:s32\' >> "$trace_root/kprobe_events"\n'
                  'echo "PTVIEW_TRACE_PROBE_RC $?" > /dev/console\n')
        for event in events:
            trace += ('echo "enable_event:'+event.replace('/',':')+':1 if retval >= 0" > "$trace_root/events/kprobes/ptview_publish/trigger"\n'
                      'echo "PTVIEW_TRACE_ENABLE_RC '+event+' $?" > /dev/console\n')
        trace += ('echo 1 > "$trace_root/events/kprobes/ptview_publish/enable"\n'
                  '/bin/busybox cat "$trace_root/trace_pipe" > /dev/vport0p1 &\n'
                  'trace_reader_pid=$!\n'
                  'echo "$trace_reader_pid" > "$trace_root/set_event_notrace_pid"\n'
                  'echo ptview_trace_start > "$trace_root/trace_marker"\n'
                  'echo PTVIEW_TRACE_START > /dev/console\n')
        child = output/'after-bootstrap.sh'
        stop_trace = (capture_end('ptview-pages', streamed=True)+
            '/bin/busybox cat /output/ptview-pages.trace-stats > /dev/vport0p1\n')
        # Console-only lifecycle observation retains notifications without probes.
        if config['page_lifecycle_ring'] is True:
            child.write_text(trace+child.read_text().replace(
                'exit "$status"',stop_trace+'exit "$status"',1))
    if config.get('boot_only'):
        # Keep the full mapped input payload and the normal QMP/pinning path.
        # This diagnostic launches no ROS2 workload or component publisher.
        script=SETUP+'\n/bin/busybox echo ROS2_PAYLOAD_BOOT > /dev/console\n/bin/busybox cat /proc/meminfo > /output/boot-meminfo\necho done > /output/done\n'
    if prepare_only:
        subprocess.run(['sh','-n'],input=script,text=True,check=True)
        for path in output.glob('*.sh'):
            subprocess.run(['sh','-n',str(path)],check=True)
        (output/'launch.sh').write_text(script)
        return dict(prepared=str(output),files=len(files),guest=False,compile=False)
    rips=[]
    def boot(extra=(),callback=None):
        observed=dict(config)
        observed['extra_qemu_args']=list(config.get('extra_qemu_args',()))+list(extra)
        rips.extend(execute(tree, output, image, observed, 2, files, script,
                timeout_seconds=config.get('timeout_seconds', 90), sampled=sampled,
                host_scheduler_trace=host_scheduler_trace,serial_observer=callback,
                sample_interval=SAMPLE_INTERVAL))
    if witness:case.observed_jit_boot(tree,image,output,boot,None)
    else:boot(callback=serial_observer)
    if sampled:
        (output/'rips.txt').write_text(''.join(f'{rip:x}\n' for rip in rips))
    if config.get('boot_only'):
        return dict(boot_only=True,image=image,payload_files=len(files),raw=str(output),
                    experimental_publication=False,workload=False)
    metrics = ros2_metrics(output, image)
    receipt=output/'run/publication.json.gz'
    if receipt.exists():
        metrics['publication']={key:value for key,value in json.loads(read(output/'run','publication.json')).items()
                                if key!='functions'}
    metrics['contention'] = json.loads((output/'contention.json').read_text())
    if sampled:
        metrics.update(sampled_rips=len(rips), sample_interval_seconds=SAMPLE_INTERVAL)
    metrics['commands_completed'] = all(status == 0 for status in metrics['statuses'].values())
    (output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    if not metrics['commands_completed'] and not keep_failed:
        raise RuntimeError('ROS 2 startup/dataflow failed: '+str(metrics['statuses']))
    return metrics


def plot_report(raw, rows, path):
    """Render retained arm observations; no workload, filtering or attribution."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot

    cycles = sorted({row['cycle'] for row in rows})
    arms = {image: {row['cycle']: row for row in rows if row['image'] == image}
            for image in ('native', 'aot')}
    def values(image, field):
        return [float(value) if (value := arms[image].get(cycle, {}).get(field)) is not None
                else float('nan') for cycle in cycles]
    figure, axes = pyplot.subplots(2, 2, figsize=(12, 7))
    fields = [('observed_max_latency_us', 'Maximum wake-up latency (us)'),
              ('host_load1_max', 'Maximum observed host load (1 minute)'),
              ('host_vcpu_runqueue_wait_ms', 'Summed vCPU runnable wait (ms)')]
    for axis, (field, label) in zip((axes[0, 0], axes[1, 0], axes[1, 1]), fields):
        counts = []
        recorded = 0
        for image, color, marker, name in [('native', '#2166ac', 'o', 'Native'),
                                            ('aot', '#d6604d', 's', 'Compiled')]:
            axis.plot(cycles, values(image, field), color=color, marker=marker, label=name)
            count = sum(arms[image].get(cycle, {}).get(field) is not None for cycle in cycles)
            recorded += count
            counts.append(f'{name}: {count}/{len(cycles)} observations')
        axis.set_title('; '.join(counts), loc='left', fontsize=8)
        if not recorded:
            axis.text(.5, .5, 'Observations unrecorded', transform=axis.transAxes, ha='center')
            axis.set_yticks([])
        axis.set_ylabel(label)
        axis.grid(alpha=.25)
    axes[0, 0].set_yscale('log')
    figure.legend(*axes[0, 0].get_legend_handles_labels(), loc='upper center',
                  bbox_to_anchor=(.5, .91), ncol=2, frameon=False)
    gaps = [(cycle, arms['aot'][cycle]['observed_max_latency_us'] -
             arms['native'][cycle]['observed_max_latency_us']) for cycle in cycles
            if all(arms[image].get(cycle, {}).get('observed_max_latency_us') is not None
                   for image in arms)]
    axes[0, 1].axhline(0, color='0.5', linewidth=.8)
    axes[0, 1].plot([cycle for cycle, _ in gaps], [gap for _, gap in gaps],
                    marker='o', color='#5e3c99')
    axes[0, 1].set_ylabel('Within-pair maximum gap (us)\nCompiled - Native')
    axes[0, 1].grid(alpha=.25)
    for axis in axes.flat:
        axis.set_xlabel('Retained pair index')
        axis.set_xticks(cycles)
    artifacts = []
    for image, name in [('native', 'Native'), ('aot', 'Compiled')]:
        observed = sorted({(row['image_bytes'], row['image_mtime_ns']) for row in rows if row['image'] == image})
        artifacts.append(name+': '+', '.join(f'{size} B; mtime_ns {stamp}' for size, stamp in observed))
    figure.suptitle('Cyclictest: retained paired maxima and host observations\n'+raw.name)
    figure.text(.02, .025, '\n'.join([*artifacts,
        'Separate guest boots; wait sums are not wake-up latency. No host-wait subtraction or causal path attribution.']), fontsize=8)
    figure.subplots_adjust(bottom=.18, top=.81, hspace=.48, wspace=.29)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=160)
    pyplot.close(figure)


def report(raw, output, *, plot=None):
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
        write_csv_stream(stream, rows, list(rows[0]))
    for name in ('pairs.csv', 'summary.json'):
        (output/name).write_text((raw/name).read_text())
    if plot is not None:
        plot_report(raw, rows, plot)
    print(json.dumps(dict(report=str(output), arms=len(rows), guest_execution='retained cohort only')))


def ros2_pairs(tree, applications, raw, config, *, retained=False, report_output=None):
    """Repeat the existing loaded dataflow, preserving its diagnostics' scope."""
    rows = []
    for cycle in range(config['pairs']):
        arms = ('native', 'aot') if cycle % 2 == 0 else ('aot', 'native')
        pair = {image: (json.loads((raw/f'{cycle:02d}-{image}'/'metrics.json').read_text())
                       if retained else collect_ros2(tree, applications, raw/f'{cycle:02d}-{image}',
                                   image, config, interference=True, keep_failed=True)) for image in arms}
        row = dict(cycle=cycle)
        for image, metrics in pair.items():
            # Successful commands and the returned state are distinct
            # observations: an echo can succeed while reporting old state.
            row[image+'_commands_completed'] = all(status == 0 for status in metrics['statuses'].values())
            row[image+'_observed_joint_positions'] = json.dumps(metrics.get('observed_joint_positions'))
            row[image+'_statuses'] = json.dumps(metrics['statuses'], sort_keys=True)
            rates = metrics.get('reported_joint_state_rates_hz', [])
            row.update({image+'_'+field: metrics.get(field) for field in (
                'max_logged_overrun_loop_ms', 'max_reported_state_delivery_gap_ms',
                'reported_lost_state_messages', 'postgres_tps', 'postgres_p99_ms')})
            row[image+'_median_reported_state_rate_hz'] = statistics.median(rates) if rates else None
            row.update({image+'_'+field: metrics['contention'].get(field) for field in (
                'host_load1_max', 'host_vcpu_runqueue_wait_ms')})
            row[image+'_guest_steal_fraction'] = (metrics['contention'].get(
                'guest_cpu_counters') or {}).get('cpu', {}).get('steal_fraction')
        for field in ('max_logged_overrun_loop_ms', 'max_reported_state_delivery_gap_ms'):
            native, aot = (row[image+'_'+field] for image in ('native', 'aot'))
            row[field+'_gap'] = aot-native if native is not None and aot is not None else None
            row[field+'_ratio'] = aot/native if native and aot is not None else None
        row['postgres_cost_ratio'] = pair['native']['postgres_tps']/pair['aot']['postgres_tps']
        rows.append(row)
        destination = report_output or raw
        destination.mkdir(parents=True, exist_ok=True)
        with (destination/'ros2-pairs.csv').open('w', newline='') as stream:
            write_csv_stream(stream, rows, list(row))
    summary = dict(pairs=len(rows), completed_status_pairs=sum(
                       row['native_commands_completed'] and row['aot_commands_completed'] for row in rows),
                   position_observations={image: dict(Counter(
                       row[image+'_observed_joint_positions'] for row in rows)) for image in ('native','aot')},
                   requested_update_rate_hz=1000,
                   simulated_hardware=True, interfering_load=True,
                   scope='Successful statuses do not establish command application; returned positions are reported separately. Logged overruns and state delivery are not a complete control-loop latency distribution')
    for field in rows[0]:
        if field.endswith(('_gap', '_ratio')):
            values = [row[field] for row in rows if row[field] is not None]
            summary[field] = dict(observed_pairs=len(values), median=statistics.median(values) if values else None)
    (destination/'ros2-summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def summarize_ros2_scopes(raw):
    """Report every retained arm and available ratio without rerunning guests."""
    raw=Path(raw)
    rows=list(csv.DictReader((raw/'scope-windows.csv').open()))
    for row in rows:
        row.pop('timing_usable',None)
    with (raw/'scope-windows.csv').open('w') as stream:
        write_csv_stream(stream,rows,list(rows[0]))
    fields=('execution_p99_us',
            'execution_max_us','inter_completion_p99_us','inter_completion_max_us','postgres_tps')
    comparisons=[]
    for cycle in sorted({int(r['cycle']) for r in rows}):
        for image in ('native','aot'):
            arms={r['mode']:r for r in rows if int(r['cycle'])==cycle and r['image']==image}
            shared,scoped=arms['workloads'],arms['process']
            row=dict(cycle=cycle,image=image)
            for key in fields:
                row[key+'_scoped_over_shared']=(float(scoped[key])/float(shared[key])
                    if shared.get(key) not in (None,'') and float(shared[key])!=0
                    and scoped.get(key) not in (None,'') else None)
            comparisons.append(row)
    with (raw/'scope-pairs.csv').open('w') as stream:
        write_csv_stream(stream,comparisons,list(comparisons[0]))
    summary_path=raw/'summary.json'
    summary=json.loads(summary_path.read_text()) if summary_path.exists() else {}
    summary.pop('existing_timing_usable_true_rows',None)
    groups=[]
    for image in ('native','aot'):
        for mode in ('workloads','process'):
            arms=[r for r in rows if r['image']==image and r['mode']==mode]
            group=next((dict(g) for g in summary.get('groups',[])
                        if g['image']==image and g['mode']==mode),{})
            group.update(image=image,mode=mode,planned_arms=len(arms),
                         observed_arms=sum(bool(r.get('execution_p99_us')) for r in arms))
            for key,operation,name in (
                ('execution_over_period',sum,'execution_over_period'),
                ('execution_samples',sum,'execution_samples'),
                ('execution_p99_us',statistics.median,'execution_p99_us_arm_median'),
                ('inter_completion_p99_us',statistics.median,'completion_p99_us_arm_median'),
                ('inter_completion_max_us',max,'completion_max_us_observed_max'),
                ('postgres_tps',statistics.median,'postgres_tps_arm_median')):
                values=[float(r[key]) for r in arms if r.get(key) not in (None,'')]
                group[name]=operation(values) if values and (key!='execution_samples' or group['observed_arms']) else None
            groups.append(group)
    summary.update(groups=groups,window_rows=len(rows),pair_rows=len(comparisons),
        scoped_over_shared={image:{key:dict(observed_pairs=len(values),
            median=statistics.median(values) if values else None)
            for key in comparisons[0] if key.endswith('_scoped_over_shared')
            for values in [[r[key] for r in comparisons if r['image']==image and r[key] is not None]]}
            for image in ('native','aot')},
        aggregation='Every retained arm is reported. Misses/samples are sums; p99/TPS are medians of per-arm values; completion max is the observed maximum. Ratios use each available scoped/shared pair. Missing values and zero denominators remain missing. Statuses, findings and positions do not filter observations.')
    summary_path.write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def ros2_scope_pairs(tree,applications,raw,config,prepare_only=False,resume_after=None):
    """One serial queue job compares a common workload scope with ROS2 scope."""
    plans=[]
    for cycle in range(config['pairs']):
        images=('native','aot')if cycle%2==0 else('aot','native')
        modes=('workloads','process')if cycle%2==0 else('process','workloads')
        for image in images:
            for mode in modes:plans.append(dict(cycle=cycle,image=image,mode=mode,
                output=str(raw/f'{cycle:02d}-{image}-{mode}')))
    resumed_index=next(i for i,p in enumerate(plans)
        if Path(p['output']).name==resume_after) if resume_after else -1
    if prepare_only:
        previews=[]
        for image in ('native','aot'):
            for mode in ('workloads','process'):
                previews.append(collect_ros2(tree,applications,raw/f'preview-{image}-{mode}',image,
                    dict(config,loop_mode=mode),interference=True,prepare_only=True))
        print(json.dumps(dict(plans=plans,remaining_plans=plans[resumed_index+1:],
            resume_after=resume_after,previews=previews,guest=False,image_build=False,
            execution='one serial queue job, with other workload guests scheduled after it')))
        return
    raw.mkdir(parents=True,exist_ok=True)
    (raw/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    (raw/'plan.json').write_text(json.dumps(plans,indent=2)+'\n')
    rows=[]
    for index,plan in enumerate(plans):
        output=Path(plan['output'])
        infrastructure_error=None
        retained_attempt=index<=resumed_index or (output/'inputs.json').exists()
        if (output/'metrics.json').exists():
            metrics=json.loads((output/'metrics.json').read_text())
        else:
            try:
                if retained_attempt:
                    # This arm was attempted before the retained interruption.
                    # Missing observations remain missing; never launch it again.
                    raise RuntimeError('Retained attempted arm has no final metrics')
                metrics=collect_ros2(tree,applications,output,plan['image'],
                    dict(config,loop_mode=plan['mode']),interference=True,keep_failed=True)
            except Exception as error:
                import traceback
                infrastructure_error='retained_incomplete' if retained_attempt else type(error).__name__
                if not retained_attempt:
                    (output/'runner-failure.json').write_text(json.dumps(dict(
                        exception=infrastructure_error,traceback=traceback.format_exc()),indent=2)+'\n')
                metrics=dict(statuses={'runner':1},publication={},controller_statistics={},
                    contention={},commands_completed=False,observed_joint_positions=None,
                    postgres_tps=None,postgres_p99_ms=None)
        receipt=metrics.get('publication',{});stats=metrics.get('controller_statistics',{})
        execution=stats.get('execution_us',{});completion=stats.get('inter_completion_us',{})
        row=dict(cycle=plan['cycle'],image=plan['image'],mode=plan['mode'],raw=plan['output'],
            infrastructure_error=infrastructure_error,
            statuses=json.dumps(metrics['statuses'],sort_keys=True),
            publication_rc=receipt.get('returncode'),pipeline_findings=receipt.get('pipeline_bugs'),
            publication_error=receipt.get('publication_error'),restoration_error=receipt.get('restoration_error'),
            linked=receipt.get('linked_entries'),restored=receipt.get('restored_entries'),
            linked_operations=receipt.get('linked_operations'),restored_operations=receipt.get('restored_operations'),
            actual_tiers=json.dumps(receipt.get('loaded_programs',{}),sort_keys=True),
            observed_joint_positions=json.dumps(metrics.get('observed_joint_positions')),
            period_us=config['period_us'],execution_samples=execution.get('samples',0),
            execution_p99_us=execution.get('p99'),execution_p999_us=execution.get('p999'),
            execution_max_us=execution.get('max'),execution_over_period=stats.get('observed_execution_over_period'),
            inter_completion_p99_us=completion.get('p99'),inter_completion_max_us=completion.get('max'),
            missing_attempts=stats.get('missing_attempts'),publisher_errors=json.dumps(stats.get('publisher_errors',{})),
            postgres_tps=metrics.get('postgres_tps'),postgres_p99_ms=metrics.get('postgres_p99_ms'),
            host_load1_max=metrics['contention'].get('host_load1_max'),
            host_vcpu_runqueue_wait_ms=metrics['contention'].get('host_vcpu_runqueue_wait_ms'))
        rows.append(row)
        with (raw/'scope-windows.csv').open('w')as stream:
            write_csv_stream(stream,rows,list(row))
        print(json.dumps(row),flush=True)
    summarize_ros2_scopes(raw)
    if any(row['infrastructure_error'] for row in rows):
        raise RuntimeError('Scoped cohort finished with retained infrastructure failures')


def scheduler_scopes(tree,applications,raw,package,config,prepare_only=False):
    'Concurrent nginx/database under default, global and scoped bodies.'
    from tools.toolchain import HOME
    raw.mkdir(parents=True,exist_ok=True)
    database=config.get('database_application','postgres')
    apps=('nginx',database)
    files=application_files(applications,('nginx','database') if database=='postgres' else ('nginx',),'postgres')
    if database=='cockroach':
        from tools.eval.workloads.applications import runtime_dependencies
        files['usr/local/bin/cockroach']=applications/'cockroach'
        files.update(runtime_dependencies({'usr/local/bin/cockroach':applications/'cockroach'},()))
    files['usr/local/bin/image-link']=HOME/'llvm-bpf/bin/image-link'
    files.update({'version/'+name:Path(source) for name,source in
                  json.loads((package/'files.json').read_text()).items()})
    nginx=application_launch(('nginx',),'postgres',5,20,1).removeprefix(SETUP)
    nginx=nginx[:nginx.index('wrk --latency')]
    postgres=application_launch(('database',),'postgres',5,20,1).removeprefix(SETUP)
    postgres=postgres[:postgres.index('pgbench --random-seed')]
    postgres=postgres.replace('shared_buffers=128MB','shared_buffers=128MB -c max_connections=300')
    setups={'nginx':nginx,'postgres':postgres}
    if database=='cockroach':
        setups['cockroach']='cockroach start-single-node --insecure --listen-addr=127.0.0.1:26257 --http-addr=127.0.0.1:8081 --store=path=/tmp/cockroach-data,size=1GiB --cache=256MiB --max-sql-memory=256MiB --pid-file=/tmp/cockroach.pid --background > /output/cockroach-start.txt 2> /output/cockroach-start.stderr\n'\
            +'cockroach workload init kv \'postgresql://root@127.0.0.1:26257/kv?sslmode=disable\' > /output/cockroach-init.txt 2> /output/cockroach-init.stderr\n'
    script=SETUP+'''bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/sched-nginx /sys/fs/cgroup/sched-postgres
'''
    script=script.replace('sched-postgres','sched-'+database)
    for app in apps:
        setup=setups[app]
        script+=f'( echo 0 > /sys/fs/cgroup/sched-{app}/cgroup.procs\n'+setup+'\n)\n'
    for app in apps:
        script+=f'$bb stat -c %i /sys/fs/cgroup/sched-{app} > /output/{app}-cgroup-id\n'
    phases=[]
    normal_option='--load-verified-tiers ' if all(
        row.split('\t')[3]=='verified' for row in (package/'image.tsv').read_text().splitlines()) else ''
    for mode in config['phases']:
        output=f'/output/{mode}'
        commands={'nginx':f'wrk --latency -t{config["nginx_threads"]} -c{config["nginx_connections"]} -d@SECONDS@s http://127.0.0.1:8080/'}
        if database=='cockroach':
            commands['cockroach']=f"cockroach workload run kv --concurrency={config['cockroach_concurrency']} --read-percent={config['cockroach_read_percent']} --duration=@SECONDS@s 'postgresql://root@127.0.0.1:26257/kv?sslmode=disable'"
        else:
            commands['postgres']=f'pgbench --random-seed=42 -n -M prepared -S -c{config["postgres_clients"]} -j{config["postgres_threads"]} -T@SECONDS@ -r -h /tmp/pg/socket -U postgres postgres'
        phase='bb=/bin/busybox\nset +e\n'
        for label,seconds in (('warm',config['warmup_seconds']),('timed',config['duration_seconds'])):
            for app,command in commands.items():
                phase+=f'''(
echo 0 > /sys/fs/cgroup/sched-{app}/cgroup.procs
$bb cat /proc/self/cgroup > {output}/{app}-{label}-cgroup
$bb cat /proc/uptime > {output}/{app}-{label}-start
{command.replace('@SECONDS@',str(seconds))} > {output}/{app}-{label}.txt 2> {output}/{app}-{label}.stderr
echo $? > {output}/{app}-{label}.rc
$bb cat /proc/uptime > {output}/{app}-{label}-end
) &
pid_{app}=$!
'''
            phase+=f'wait "$pid_nginx"\nwait "$pid_{database}"\n'
        phase+=f'$bb cat /sys/fs/cgroup/sched-nginx/cgroup.procs > {output}/nginx-members\n$bb cat /sys/fs/cgroup/sched-{database}/cgroup.procs > {output}/{database}-members\n'
        child=raw/(mode+'.sh');child.write_text(phase);files[child.name]=child;phases.append(child)
        script+=f'$bb mkdir -p {output}\n'
        command=f'$bb sh /{child.name}'
        if mode!=config.get('default_phase','global-off'):
            scope='--cgroup /sys/fs/cgroup/sched-'+config.get('scoped_application','nginx')+' ' if mode==config.get('scoped_phase','nginx-on-postgres-off') else ''
            command=f'/usr/local/bin/image-link --result {output}/publication.json --jit-metadata '+normal_option+scope+'/version/image.tsv -- '+command
        script+=f'set +e\n{command} > {output}/controller.stdout 2> {output}/controller.stderr\necho $? > {output}/controller.rc\nset -e\n'
    script+='''su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop' postgres > /output/database-stop.txt 2>&1
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
cp /tmp/pg/server.log /output/database-server.log
dmesg > /output/dmesg
echo done > /output/done
'''
    if database=='cockroach':
        stop=script.index("su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop'")
        end=script.index('nginx -p /tmp/nginx/',stop)
        script=script[:stop]+'$bb kill -TERM "$($bb cat /tmp/cockroach.pid)"\n'+script[end:]
        script=script.replace('cp /tmp/pg/server.log /output/database-server.log\n','')
    first='$bb mkdir -p /output/'+config['phases'][0]
    script=script.replace(first,'echo CASE_REALTIME_START > /dev/console\n'+first,1)
    script=script.replace('dmesg > /output/dmesg','echo CASE_REALTIME_END > /dev/console\ndmesg > /output/dmesg',1)
    for child in phases:subprocess.run(['sh','-n',str(child)],check=True)
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    (raw/'launch.sh').write_text(script)
    if prepare_only:
        for source in files.values():source.stat()
        print(json.dumps(dict(guest=False,image_build=False,host_compile=False,
            phases=config['phases'],shells_parsed=1+len(phases),staged_files=len(files),
            guest_memory_mib=config['guest_memory_mib'],cpus=4,package=str(package))))
        return
    (raw/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    execute(tree,raw,'native',dict(config,host_cpus=[0,1,2,3],threads=4),
        config['duration_seconds']*3,files,script,timeout_seconds=config['timeout_seconds'])
    scheduler_scope_report(raw,config)


def scheduler_scope_report(raw,config):
    metrics={};rows=[]
    for mode in config['phases']:
        def retained(name):
            try:return read(raw/'run',mode+'/'+name)
            except FileNotFoundError:return ''
        def number(pattern,text):
            matches=re.findall(pattern,text,re.M)
            return float(matches[-1]) if matches else None
        publication=retained('publication.json')
        receipt=json.loads(publication) if publication else {}
        metrics[mode]=dict(publication=receipt,controller_rc=retained('controller.rc').strip())
        for app in ('nginx',config.get('database_application','postgres')):
            text=retained(app+'-timed.txt');stderr=retained(app+'-timed.stderr')
            if app=='nginx':
                rate=number(r'Requests/sec:\s+([\d.]+)',text)
                latency=re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)\b',text,re.M)
                latency=float(latency[1])*{'us':.001,'ms':1,'s':1000}[latency[2]] if latency else None
                errors=re.search(r'Socket errors: connect (\d+), read (\d+), write (\d+), timeout (\d+)',text)
                errors=dict(zip(('connect','read','write','timeout'),map(int,errors.groups()))) if errors else {key:0 if text else None for key in ('connect','read','write','timeout')}
                errors['http']=number(r'Non-2xx or 3xx responses: (\d+)',text) or (0 if text else None)
            elif app=='cockroach':
                final=text.rsplit('__result\n',1)[-1].splitlines() if '__result\n' in text else []
                columns=final[0].split() if final else []
                rate=float(columns[3]) if len(columns)>=9 else None
                latency=float(columns[7]) if len(columns)>=9 else None
                errors=dict(workload_errors=int(columns[1]) if len(columns)>=9 else None,
                            operations=int(columns[2]) if len(columns)>=9 else None)
            else:
                rate=number(r'^tps = ([\d.]+)',text)
                latency=number(r'latency average = ([\d.]+) ms',text)
                errors=dict(failed_transactions=number(r'number of failed transactions:\s*(\d+)',text),
                            error_messages=len(re.findall(r'ERROR|FATAL',stderr)))
            item=dict(phase=mode,application=app,throughput=rate,
                latency_ms=latency,latency_metric='average' if app=='postgres' else 'p99',
                returncode=retained(app+'-timed.rc').strip(),errors=json.dumps(errors,sort_keys=True),
                start_uptime=retained(app+'-timed-start').strip(),end_uptime=retained(app+'-timed-end').strip(),
                cgroup=retained(app+'-timed-cgroup').strip(),publication_rc=receipt.get('returncode'),
                linked=receipt.get('linked_entries'),restored=receipt.get('restored_entries'),
                tiers=json.dumps(receipt.get('loaded_programs',{}),sort_keys=True))
            rows.append(item);metrics[mode][app]=item
    with (raw/'results.csv').open('w') as stream:write_csv_stream(stream,rows,list(rows[0]))
    (raw/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(rows))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--applications', type=Path, default=Path('/workspaces/store/apps/static'))
    parser.add_argument('--run', required=True)
    parser.add_argument('--resume-after-arm',help='reuse retained scoped results and launch only original arms after this attempted arm')
    parser.add_argument('--quiet-lock',type=Path,help='hold the shared task quiet marker for this timed cohort')
    parser.add_argument('--loop-package', type=Path, help='already prepared scheduling/timer component version; no compilation')
    parser.add_argument('--loop-native-function',action='append',default=[],
        help='leave this function Native: its plan line becomes table-only, not linked as an entry')
    parser.add_argument('--retain-loop-version',action='store_true',
        help='reuse the experiment program-FD holder until guest shutdown, including after rollback')
    parser.add_argument('--loop-mode', choices=('shared', 'process','workloads'), default='process',
        help='global text publication, ROS2 process scope, or one cgroup shared by all measured workloads')
    parser.add_argument('--witness-function',help='separate untimed retained-version entry observation')
    parser.add_argument('--bootstrap-package',type=Path,help='publish a retained repair globally before the scoped arm')
    parser.add_argument('--map-create-package',type=Path,help='retained approved map_create fix held through this guest')
    parser.add_argument('--map-create-native-package',type=Path,help='retained Native register-ABI holder in mixed-image cohorts')
    parser.add_argument('--map-create-aot-package',type=Path,help='retained AOT syscall holder in mixed-image cohorts')
    parser.add_argument('--compare-loop-scopes',action='store_true',help='alternate common-workload and ROS2 process scopes in one serial cohort')
    parser.add_argument('--publication-diagnostic',action='store_true',help='separate untimed QMP samples at publication')
    parser.add_argument('--ros2-statistics',action='store_true',help='retain the installed controller statistics topics')
    parser.add_argument('--ros2-diagnostic',action='store_true',help='untimed event trace of the loop thread and a per-call probe inside and outside its scope')
    parser.add_argument('--boot-only',action='store_true',help='diagnose the full ROS2 payload and normal pinning without loading components or running the workload')
    parser.add_argument('--guest-kernel-args',default='',help='explicit untimed boot diagnostics; the default kernel arguments stay unchanged')
    parser.add_argument('--guest-console-seconds',type=int,default=None,
        help='override the console-silence allowance for one guest; the default stays the configured 90s')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--pilot-image', choices=('native', 'aot'), default='native')
    parser.add_argument('--boot-image',type=Path,help='boot this prebuilt kernel instead of the tree image '
        '(case 3 PREEMPT_RT comparison: an official distribution build, nothing compiled)')
    parser.add_argument('--pilot-sample', action='store_true')
    parser.add_argument('--pilot-event-trace', action='store_true',
                        help='qualify event capture on the existing short pilot workload')
    parser.add_argument('--host-scheduler-trace', action='store_true',
                        help='optional host tracefs scheduling diagnostic; timings include its overhead')
    parser.add_argument('--report-output', type=Path)
    parser.add_argument('--report-plot', type=Path,
                        help='optional static figure for the retained cyclictest report; requires matplotlib')
    parser.add_argument('--report-input', type=Path,
                        help='retained arm directory for event or host-scheduler reduction')
    parser.add_argument('--scheduler-config',type=Path,help='existing scheduler-scopes configuration')
    parser.add_argument('phase', choices=('scheduler-newidle', 'scheduler-newidle-report', 'scheduler-scopes', 'scheduler-scopes-report', 'pilot', 'contention-pilot', 'contention-report', 'host-scheduler-report', 'tools-pilot', 'integrity-pilot', 'ros2-pilot', 'ros2-load-pilot', 'ros2-pairs', 'ros2-pairs-report', 'ros2-report', 'pairs', 'attribute', 'trace', 'trace-report', 'report'))
    args = parser.parse_args()
    raw = args.tree/'raw/realtime'/args.run
    if args.phase in ('scheduler-newidle','scheduler-newidle-report','scheduler-scopes','scheduler-scopes-report'):
        config=json.loads((raw/'config.json' if args.phase.endswith('-report') else args.scheduler_config or HERE/'scheduler-scopes-20261130'/('newidle-config.json' if args.phase.startswith('scheduler-newidle') else 'config.json')).read_text())
        if args.phase.endswith('-report'):scheduler_scope_report(raw,config)
        else:scheduler_scopes(args.tree,args.applications,raw,args.loop_package,config,args.dry_run)
        return
    config_path = raw/'config.json' if args.phase in ('trace-report', 'ros2-report', 'ros2-pairs-report', 'contention-report', 'host-scheduler-report', 'report') else HERE/'config.json'
    config = json.loads(config_path.read_text())
    if args.loop_package:
        config.update(loop_package=str(args.loop_package), loop_mode=args.loop_mode)
    if args.loop_native_function:config['loop_native_functions']=args.loop_native_function
    if args.retain_loop_version:config.update(retain_loop_version=True,tree=str(args.tree))
    if args.witness_function:config['witness_function']=args.witness_function
    if args.bootstrap_package:config['bootstrap_package']=str(args.bootstrap_package)
    if args.map_create_package:config['map_create_package']=str(args.map_create_package)
    if args.map_create_native_package or args.map_create_aot_package:
        config['map_create_packages']={image:str(path)for image,path in
            (('native',args.map_create_native_package),('aot',args.map_create_aot_package))if path}
    if args.compare_loop_scopes:
        config['compare_loop_scopes']=True
        config['ros2_statistics']=True
    if args.publication_diagnostic:config['publication_diagnostic']=True
    if args.ros2_statistics:config['ros2_statistics']=True
    if args.ros2_diagnostic:config['ros2_diagnostic']=True
    if args.boot_only:config['boot_only']=True
    if args.guest_kernel_args:config['kernel_args']=args.guest_kernel_args
    if args.guest_console_seconds:config['timeout_seconds']=args.guest_console_seconds
    if args.boot_image:config['boot_image']=str(args.boot_image)
    if args.dry_run:
        if args.compare_loop_scopes:
            ros2_scope_pairs(args.tree,args.applications,raw,config,prepare_only=True,resume_after=args.resume_after_arm)
            return
        if args.phase.startswith('ros2-'):
            print(json.dumps(collect_ros2(args.tree,args.applications,raw/'preview',args.pilot_image,config,
                interference=args.phase in ('ros2-pairs','ros2-load-pilot'),prepare_only=True)))
            return
        script = launch(config, config['duration_seconds'])
        subprocess.run(['sh', '-n'], input=script, text=True, check=True)
        print(json.dumps(dict(phase=args.phase, config=config, applications=str(args.applications),
            loop_package=str(args.loop_package), mode=args.loop_mode,
            compile=False, guest=False, scope='package and binding are measured only after restored-image execution')))
        return
    if args.phase == 'report':
        report(raw, args.report_output or raw/'report', plot=args.report_plot)
        return
    if args.phase == 'ros2-pairs-report':
        ros2_pairs(args.tree, args.applications, raw, config, retained=True,
                   report_output=args.report_output or raw/'report')
        return
    if args.phase == 'ros2-report':
        print(json.dumps(ros2_metrics(raw/('pilot-'+args.pilot_image), args.pilot_image)))
        return
    if args.phase == 'contention-report':
        print(json.dumps(contention_metrics(raw/('pilot-'+args.pilot_image)), indent=2))
        return
    if args.phase == 'host-scheduler-report':
        output = args.report_input or raw/('pilot-'+args.pilot_image)
        result = host_scheduler_metrics(output, args.report_output or output/'host-scheduler-recovered.json')
        print(json.dumps(dict(pins=result['pins'], complete_intervals=len(result['intervals']))))
        return
    if args.phase == 'trace-report':
        started = time.monotonic()
        usage = [resource.getrusage(kind) for kind in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
        result = wakeup_context(captured_path((args.report_input or raw/('00-'+args.pilot_image))/'run', 'latency'),
                               'cyclictest', priority=99-config['priority'])
        finished = time.monotonic()
        final_usage = [resource.getrusage(kind) for kind in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
        if args.report_output:
            args.report_output.write_text(json.dumps(result, indent=2)+'\n')
            args.report_output.with_suffix('.timing.json').write_text(json.dumps(dict(
                wall_seconds=finished-started,
                self_cpu_seconds=sum((getattr(final_usage[0], key)-getattr(usage[0], key))
                                     for key in ('ru_utime', 'ru_stime')),
                worker_cpu_seconds=sum((getattr(final_usage[1], key)-getattr(usage[1], key))
                                       for key in ('ru_utime', 'ru_stime')),
                scope='retained event decoding and global correlation; excludes result serialization'),
                indent=2)+'\n')
        print(json.dumps(result))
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
''', timeout_seconds=90, host_scheduler_trace=args.host_scheduler_trace)
        print((output/'contention.json').read_text())
        return
    if args.phase in ('ros2-pilot', 'ros2-load-pilot'):
        print(json.dumps(collect_ros2(args.tree, args.applications, raw/('pilot-'+args.pilot_image), args.pilot_image, config,
                                     interference=args.phase == 'ros2-load-pilot',
                                     host_scheduler_trace=args.host_scheduler_trace,
                                     sampled=args.pilot_sample)))
        return
    if args.phase == 'ros2-pairs':
        if args.compare_loop_scopes:ros2_scope_pairs(args.tree,args.applications,raw,config,resume_after=args.resume_after_arm)
        else:ros2_pairs(args.tree, args.applications, raw, config)
        return
    if args.phase in ('pilot', 'tools-pilot', 'integrity-pilot'):
        print(json.dumps(collect(args.tree, args.applications, raw/('pilot-'+args.pilot_image), args.pilot_image, config, 2,
                                 sampled=args.pilot_sample, tools_only=args.phase == 'tools-pilot',
                                 postgres_integrity=args.phase == 'integrity-pilot',
                                 host_scheduler_trace=args.host_scheduler_trace, traced=args.pilot_event_trace)))
        return
    rows = []
    for cycle in range(config['pairs'] if args.phase == 'pairs' else 1):
        arms = ('native', 'aot') if cycle % 2 == 0 else ('aot', 'native')
        pair = {}
        for image in arms:
            pair[image] = collect(args.tree, args.applications, raw/f'{cycle:02d}-{image}',
                                  image, config, config['duration_seconds'], args.phase == 'attribute',
                                  traced=args.phase == 'trace', host_scheduler_trace=args.host_scheduler_trace)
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
            write_csv_stream(stream, rows, list(rows[0]))
    summary = dict(pairs=len(rows), instrumented=args.phase in ('attribute', 'trace') or args.host_scheduler_trace,
                   host_scheduler_instrumented=args.host_scheduler_trace,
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
    from tools.common import quiet_main
    quiet_main(main)
