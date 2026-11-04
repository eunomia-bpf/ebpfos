# Native exit release survives user join and an ordinary RCU grace period

## Question and setup

The [preceding poll prototype](../../process-versions/pipe-poll-merge-wait/README.md) sampled
ongoing native task exit after user join. This control directly keeps one
real file-release callback asleep during that exit, then compares user join,
an ordinary RCU grace period and the worker's final switch-out.

The small C module exposes a controller and a test file with native
`file_operations.open/release`. A C++ thread calls `unshare(CLONE_FILES)`,
opens the test file, publishes its TID and blocks on a one-byte pipe
barrier. The parent verifies that the test fd is absent from its own table
(`F_GETFD=-1`, `EBADF`) and the module retains the actual worker task.
The parent triggers exit; the worker returns without closing the private
file. Native exit performs its final file cleanup and invokes the callback.

In paused cases, the callback uses `wait_event` on a private queue. The
observer records its actual worker identity, task context, NULL `mm`,
`PF_EXITING`, and PREEMPT_RCU read nesting zero. It examines the queue under
its own lock, recording the same entry and function before/after the first
grace period and after the hold. The callback uses neither an RCU read
critical section nor a replacement wait function. Unpaused controls return
immediately. Each guest runs paused/unpaused × hold 3/20 ms × six repeats:
12 paused cases and 12 controls. The parent joins once per case, executes
one first `synchronize_rcu()`, holds, opens the callback gate, observes
terminal task state, executes a second `synchronize_rcu()` and drops its
task reference. The final callback counter is written immediately before
its C return; the counter alone is not a frame-completion barrier.

No native pipe fields, source kernel or scheduler callbacks are changed.
The private file operations and controller retain module ownership; code
is resident throughout. This is a native boundary control, not an eBPF
kernel, verifier load, function switch, module-unload test or retirement
implementation.

## What ran and the first run's withdrawn scope

Only these two results directories were created:

| Raw path | Guest outcome | Terminal observation scope |
|---|---|---|
| `results/px1-user-join-exit-release-20261010a/` | 24 cases pass, `PX1_EXIT=0` | CPU-first readings retained as diagnostics |
| `results/px1-user-join-exit-release-20261010b/` | 24 cases pass, `PX1_EXIT=0` | Corrected state-first readings |

The unchanged [focused native runner](../rcu-function-switch/run.py) builds
with native Kbuild and static C++17, then boots QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. It reads the canonical
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. The temporary
initrd contains the small module/client and BusyBox. No canonical IR, BTF
or image was copied; no whole-image batch ran.

Both consoles identify **Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC**, built **Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu
**13.3.0-6ubuntu2~24.04.1**, GNU ld **2.42**. Recorded host identities are
GCC/G++ 13.3.0, ld 2.42, QEMU **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. Each guest reports 24 user joins,
24 callbacks, 24 first graces, 24 second graces and zero case errors.
Builds, runners and extraction succeed; neither console contains a
WARNING/Oops/kernel BUG or guest failure.

After run A passed, source review caught a limitation in the observer:
it acquired `on_cpu` before reading `__state`. A saved pair `(128,0)`
can combine an earlier off-CPU value with a later `TASK_DEAD` value and
does not establish final switch-out. This was not an executed assertion
failure. Run A's entire telemetry remains, but its terminal-observation
interpretation is withdrawn. `first-probe.c.gz` and
`source-audit-limit.json.gz` preserve that source and explanation.

Run B changes only the comment and order of those two reads: read state
first, then acquire `on_cpu`. The source argument for this native x86
control uses [do_task_dead](../../../../../kernel/kernel/sched/core.c): the
worker enters irrevocable `TASK_DEAD` before its final schedule, which
never returns. The scheduler's `finish_task` releases `on_cpu` to zero.
Observing that state before acquiring zero supplies the intended final
switch-out boundary for this retained worker. General intermediate
snapshots remain separate field readings, not a frozen task or instruction
trace. The CSV labels every A case `cpu-first-diagnostic` and every B case
`state-first`, with a separate source-audit record for A.

## Corrected results

| Observation in run B | Cases | Result |
|---|---:|---|
| Private exit file and actual retained worker | 24 | One open, same TID, fd absent from parent |
| Join finished before callback's start timestamp | 9 | Post-join sample has calls=0; later callback begin is after sample |
| Paused callback before/after first grace and after hold | 12 | State 2, off CPU, calls=1, returns=0, same wait entry/function |
| Open private gate, then observe terminal task | 24 | State 128 read first, acquire `on_cpu=0`, returns=1, no wait entry |
| Second ordinary RCU grace completes | 24 | Same final task/callback values |

Immediately after join, the 12 paused cases split into eight callbacks
already sleeping and four not yet started. The 12 controls split into
seven saved terminal pairs and five callbacks not yet started. For all
nine not-yet-started cases, the eventual callback start timestamp is later
than the post-join snapshot timestamp by 2,610–57,520 ns. This records an
actual later callback invocation rather than inferring execution from a
task-state field. All paused callbacks subsequently remain asleep across
the first grace period and hold, with task identity, entry and function
unchanged. Their read nesting is zero.

Run A independently reports the same 12 paused callbacks across its first
graces and 24 eventual callback returns. Its post-join counts are eight
paused callbacks sleeping/four not yet started and ten control terminal
pairs/two not yet started. These counts and timings stay in the CSV;
the CPU-first terminal pairs retain the stated limitation.

Run B elapsed samples, minimum / median / maximum in ns:

| Interval | Samples | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| User join, unpaused | 12 | 149,090 | 256,480 | 3,504,900 |
| User join, paused | 12 | 83,760 | 136,345 | 3,006,890 |
| First grace, unpaused | 12 | 5,314,000 | 104,621,170 | 123,959,280 |
| First grace, paused | 12 | 4,737,150 | 99,368,095 | 126,271,600 |
| Paused callback duration | 12 | 11,159,150 | 110,091,480 | 143,015,000 |
| User join end to paused callback return marker | 12 | 11,133,350 | 110,097,780 | 142,998,310 |
| Gate release to paused callback return marker | 12 | 80,100 | 192,960 | 3,441,880 |
| Gate release to paused terminal sample | 12 | 113,980 | 267,125 | 3,510,380 |
| Second grace, unpaused | 12 | 3,230,950 | 3,832,790 | 4,720,890 |
| Second grace, paused | 12 | 3,232,520 | 3,878,410 | 7,681,990 |

Unpaused callback markers span 30–230 ns; the markers exclude their own
surrounding instrumentation and C return. Paused durations include native
grace-period work, deliberate holds, observer work and scheduling. The
gate-to-terminal interval includes polling with `usleep_range(20,40)`;
it does not isolate exit cost. Both guests retain clock notices: switches
to `kvm-clock` at 1.210727/1.056119 s, watchdog remote-read timeouts at
2.727708/1.673230 s. The second console also records a greatest-stack-depth
informational message at 6.026769 s. These notices and samples support
neither a latency bound nor a compiled-runtime performance comparison.

## Source explanation and retirement limits

[mm_release](../../../../../kernel/kernel/fork.c) clears and futex-wakes
`clear_child_tid`; [do_exit](../../../../../kernel/kernel/exit.c) calls exit-mm
cleanup before file cleanup, exit task work and final `do_task_dead`.
[__fput](../../../../../kernel/fs/file_table.c) invokes the file release before
dropping file-operations ownership. Final fput can run through task work;
the measured callback's current TID, NULL `mm` and `PF_EXITING` establish
its observed worker-exit context without assuming it ran immediately
inside `exit_files`. This explains why a user join can precede the callback.

An ordinary RCU grace period drains its reader class. The sleeping release
has zero read nesting and is not covered merely because it is old code.
A runtime must retain or drain that callback's execution and registrations
using their actual source contracts. After the corrected terminal sample,
this worker cannot return to its exit-release frame. The next CPU can
still execute scheduler-tail cleanup after clearing `on_cpu`, and unrelated
or queued callbacks can retain old functions. Neither this sample nor the
second grace period proves that all such holders are absent. No code is
retired here. This extends the [existing user-join lesson](../../../../../archive/lessons/px1-user-thread-join-kernel-exit.md).

## Evidence and extraction

[measurements.csv](measurements.csv) is 43,157 bytes: 57 records and 185
union columns. It retains all 162 distinct source fields in each of 48
cases, six client/module/derived summaries, two exact console insertions
and the first source-audit limitation. Derived durations and signed
join/release-to-callback intervals preserve callbacks that finish before
the parent action. Extraction validates the complete case matrix,
identities, callback counts/context, wait registrations, source timelines,
both grace periods and numerical terminal samples. A numeric check of A's
saved pair does not restore its withdrawn synchronization interpretation.

The complete raw console, rather than the runner's line-filtered summary,
contains the source fields. One exact watchdog message splits run A
case 2's `dead_gate_open`; one exact stack-depth message splits run B
case 23's `private_fd`. After inspecting the complete consoles, the
extractor removes only those literal fragments from a parsing copy at
checked case/neighbor positions. Their full CRLF bytes remain JSON-encoded
in separate CSV records. Raw is unchanged; the informational stack message
is not classified as a failure. No broad message filter is introduced.

Run A retains eight gzip files, 35,910 bytes; run B retains six, 32,652
bytes. Both include commands, complete console, build, host identities,
runner and summary; A additionally retains its original source and scope
withdrawal. Both results directories are cited above and covered by this
analysis and its adjacent CSV. Duplicate plaintext is removed only after
both documents are pushed; all 14 compressed raw files remain.
