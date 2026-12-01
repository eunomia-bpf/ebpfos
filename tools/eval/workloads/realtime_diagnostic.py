"""Untimed diagnostic around the ROS 2 control loop's timed interval.

One guest records, for the loop thread (the SCHED_FIFO 50 thread of the
controller manager): scheduler wakeups and switches, interrupt, softirq and
hrtimer events, its system calls, and entries into the original scheduler and
timer bodies. A per-call probe runs once inside the loop's scope (child of the
manager's shell) and once outside, before the trace starts. Nothing here
changes the workload, the component version or its scope.
"""
import subprocess
from pathlib import Path

from runtime.measure.native_trace import capture_start, capture_end

HERE = Path(__file__).resolve().parents[3]/'experiments/perf/realtime'
EVENTS = ('sched/sched_wakeup', 'sched/sched_switch', 'sched/sched_migrate_task',
          'irq/irq_handler_entry', 'irq/irq_handler_exit', 'irq/softirq_entry', 'irq/softirq_exit',
          'timer/hrtimer_expire_entry', 'timer/hrtimer_expire_exit',
          'raw_syscalls/sys_enter', 'raw_syscalls/sys_exit')
FILTERS = {'sched/sched_wakeup': '@WK@', 'sched/sched_migrate_task': '@WK@',
           'sched/sched_switch': '@SW@',
           'raw_syscalls/sys_enter': '@SY@', 'raw_syscalls/sys_exit': '@SY@'}
# Original bodies of functions in the scheduler and timer version, on the
# loop's wakeup and timer paths.
PROBED_FUNCTIONS = ('try_to_wake_up', 'ttwu_do_activate', 'wakeup_preempt', 'enqueue_task_fair',
                    'pick_next_task_fair', '__schedule', 'do_nanosleep', 'hrtimer_nanosleep',
                    'update_curr', 'activate_task', 'dequeue_task', 'resched_curr', 'put_prev_set_next_task',
                    'hrtimer_cancel')


def files(output):
    """Stage the trace reader and the compiled per-call probe."""
    from tools.toolchain import path
    probe = output/'scope-probe'
    subprocess.run(['gcc', '-O2', '-static', '-o', str(probe), str(HERE/'scope_probe.c'), '-lpthread'], check=True)
    return {'usr/local/bin/trace-drain': path('trace-drain'), 'usr/local/bin/scope-probe': probe}


def manager_launcher():
    """Shell text run by the manager's shell before it execs the manager."""
    return ('( while [ ! -e /output/diag-go-scoped ]; do /bin/busybox sleep 0.05; done; '
            '/usr/local/bin/scope-probe > /output/scope-probe-scoped.txt 2>/output/scope-probe-scoped.stderr; '
            'echo $? > /output/scope-probe-scoped.rc ) &\n')


def snapshot(moment):
    text = ''
    for name in ('interrupts', 'softirqs', 'stat'):
        text += f'/bin/busybox cat /proc/{name} > /output/diag-{name}-{moment}\n'
    text += ('for t in $diag_tids; do\n'
             f' /bin/busybox cat /proc/$t/stat > /output/diag-loop-$t-stat-{moment} 2>&1\n'
             f' /bin/busybox cat /proc/$t/status > /output/diag-loop-$t-status-{moment} 2>&1\n'
             f' /bin/busybox cat /proc/$t/schedstat > /output/diag-loop-$t-schedstat-{moment} 2>&1\n'
             'done\n'
             'if [ -x /usr/local/bin/bpftool ]; then\n'
             f' /usr/local/bin/bpftool -j prog show > /output/diag-progs-{moment}.json 2>/output/diag-progs-{moment}.stderr\n'
             'fi\n')
    return text


def begin():
    scan = r'''
echo 1 > /proc/sys/kernel/bpf_stats_enabled
/bin/busybox touch /output/diag-go-scoped
diag_wait=0
while [ ! -e /output/scope-probe-scoped.rc ] && [ "$diag_wait" -lt 900 ]; do
 /bin/busybox sleep 0.1
 diag_wait=$((diag_wait+1))
done
/usr/local/bin/scope-probe > /output/scope-probe-plain.txt 2>/output/scope-probe-plain.stderr
echo $? > /output/scope-probe-plain.rc
: > /output/diag-threads
for st in /proc/[0-9]*/task/[0-9]*/stat; do
 read -r diag_line < "$st" 2>/dev/null || continue
 case "$diag_line" in *"(ros2_control_no)"*)
  diag_t=${st#/proc/*/task/}
  diag_t=${diag_t%/stat}
  echo "$diag_t $(echo "$diag_line" | /bin/busybox sed 's/^.*) //' | /bin/busybox awk '{print $37, $38, $39}')" >> /output/diag-threads
  ;;
 esac
done
diag_tids=$(/bin/busybox awk '$3 == 50 {printf "%s ", $1}' /output/diag-threads)
echo "$diag_tids" > /output/diag-loop-tids
wk=
sw=
sy=
for t in $diag_tids; do
 wk="$wk${wk:+ || }pid == $t"
 sw="$sw${sw:+ || }prev_pid == $t || next_pid == $t"
 sy="$sy${sy:+ || }common_pid == $t"
done
[ -n "$wk" ] || { wk='pid == 0'; sw='prev_pid == 0'; sy='common_pid == 0'; }
'''
    trace = capture_start(EVENTS, filters=FILTERS, buffer_kb=8192, stream_prefix='ros2diag', parallel=True)
    trace = trace.replace('@WK@', '"$wk"').replace('@SW@', '"$sw"').replace('@SY@', '"$sy"')
    probes = ''
    for function in PROBED_FUNCTIONS:
        probes += (f'echo "p:diagkp_{function} {function}" >> "$trace_root/kprobe_events"\n'
                   f'echo "kprobe {function} $?" >> /output/diag-kprobe-rc\n'
                   f'echo 1 > "$trace_root/events/kprobes/diagkp_{function}/enable" 2>>/output/diag-kprobe-rc\n')
    return (scan+trace+probes+snapshot('start')+
            'echo diag_window_start > "$trace_root/trace_marker"\n')


def end():
    return ('echo diag_window_end > "$trace_root/trace_marker"\n'+snapshot('end')+
            capture_end('ros2diag', streamed=True, parallel=True))
