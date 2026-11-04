# A sleeping reader keeps its completed prefix during work cancellation

The completed native KVM run passed all 24 cases. After the first invocation
consumed chunk A and slept, cancelling its queued successor still allowed
that entered invocation to read B. It left C/D in the real pipe. Flushing
instead ran the successor and consumed C/D. Neither API restored A.

This extends the [timer-created successor control](../timer-queued-work-drain/README.md)
with actual Linux pipe consumption, rather than only callback counts.
[Cancellation of an earlier completed request's retry](../../performance/work-cancel-pipe-history/README.md)
is a separate earlier control; here the original invocation is still asleep
with only its prefix complete when cancellation begins.

## Setup and measured source

[Native module](probe.c), [static C++ client](client.cpp),
[Makefile](Makefile), [extractor](extract.py), [complete CSV](measurements.csv).
No product file, kernel source, verifier or budget changed. Python runs the
fixture and extracts reports; kernel operations run in C, with C++ as client.

The existing runner `experiments/proto/archive/runtime/rcu-function-switch/run.py` builds one
module against `.build/kvm-test-kernel-x86_64`, builds the static client and
starts QEMU with `-enable-kvm -cpu host -smp 4 -m 512`. It reads the existing
kernel image in place. This is one small native guest, not a whole-image batch.

Actual guest: Linux **7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC
Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu **13.3.0-6ubuntu2~24.04.1**,
GNU ld **2.42**. Host GCC/G++ have the same version; QEMU is **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. These are identities reported by the
existing native image and current tools, not a claim that the dirty image
matches today's entire shared checkout. No compiled eBPF or stock-verifier
admission was attempted.

Each case has four uniform, distinguishable chunks: A repeated B bytes,
then B/C/D each repeated B bytes, where the chunk width B is 1, 7 or 64.
The client writes all 4B bytes once to a nonblocking private pipe, checks
that full write, then closes the writer. The module holds only an `fget`
reference to the reader. It keeps no writer reference that could delay EOF.
Only the native work reads the stream until it has been drained; the client
then checks every residual byte and EOF. The module releases its reader
reference after those checks.

The real callback sequence is:

1. `call_rcu` queues a known root; `rcu_barrier` joins that root, which queues
   the first work invocation. That work calls `kernel_read` for A, verifies
   every byte, retains the consumed count, and waits on a private gate.
2. The controller observes the actual worker uninterruptible/off CPU with
   its actual wait entry. A timer armed for the next tick fires in softirq
   context and successfully queues the same work while the first sleeps.
3. After a 3/20 ms hold, `timer_shutdown_sync` closes this known timer
   producer. A referenced native kthread calls `cancel_work_sync` (mode 0)
   or `flush_work` (mode 1). The controller observes that thread blocked
   and the first work still on the same wait entry, then holds another
   3/20 ms. Only one B-byte read has completed at each held snapshot.
4. Opening the private gate lets the first work read B. Its rearm attempt
   is suppressed by timer shutdown. Flush also lets the second invocation
   read C then D; cancel has removed that invocation. The drain joins the
   work API, signals a permanent completion, and returns; the controller
   calls `kthread_stop` while holding its task reference.
5. After another 3/20 ms observation window, the client reads the remaining
   pipe content through EOF. It checks exact C/D for cancel, empty for flush.
   All native reads check both returned length and each expected byte.

The pre-return counters and timestamps are observations inside callback
bodies. Work API completion supplies the actual join; those markers alone
would not. The wait entry belongs to the private gate, not a pipe wait queue.
The pipe reads do not sleep because their full input is already present.
Thus the fixture isolates partial progress across a component-like sleep
without measuring blocked pipe-read behavior.

## Results

[CSV](measurements.csv): 24 cases, each with all **240 distinct source fields**,
plus derived timings/history, four exact console insertions, one interrupted
host attempt, one failed extraction, client/module verdicts, totals and two
mode groups: **35 records, 269 columns, 32,329 bytes**.

| Observation | Cancel, 12 cases | Flush, 12 cases |
|---|---:|---:|
| Timer queues successor successfully | 12 | 12 |
| Prefix already consumed while drain waits | B bytes each | B bytes each |
| Running + pending bits before drain | 3 | 3 |
| Busy bits while drain sleeps | 2, running only | 3, running + pending |
| Both drain API return values | true | true |
| Executed work bodies | 12 | 24 |
| Completed native pipe reads | 24 | 48 |
| Native consumed bytes | 576 | 1,152 |
| Client residual bytes | 576, exact C/D | 0 |
| EOF checks | 12 | 12 |
| Content errors / body overlaps | 0 / 0 | 0 / 0 |

Totals: 24 RCU callbacks, 24 timer callbacks, 36 work invocations,
72 native reads. All **2,304 input bytes** are accounted for: 1,728 native
consumed bytes plus 576 client residual bytes. All 36 timer rearm attempts
return zero with no pending timer; shutdown has removed its function.
The allocated work item still retains `work_fn` after draining. Neither
that stored pointer nor actual native code is retired here.

All twelve second invocations use the same observed worker task as the
first, and none overlaps its body. This is measured placement in this run,
not a generic worker-placement guarantee. The native workqueue's
non-reentrance conditions hold: same function, same workqueue, no
reinitialization while live (`kernel/Documentation/core-api/workqueue.rst`).

Native timings below are min / median / max in **nanoseconds**, twelve cases
per mode. They include scheduling, instrumentation and deliberate holds.

| Interval | Cancel | Flush |
|---|---:|---:|
| RCU barrier | 5,295,740 / 9,036,220 / 45,523,310 | 5,437,470 / 42,518,340 / 44,445,430 |
| Arm to timer entry | 1,757,850 / 2,825,860 / 2,929,760 | 1,878,360 / 2,418,095 / 2,915,370 |
| Timer shutdown | 180 / 510 / 1,010 | 180 / 260 / 800 |
| Drain call including gate hold | 3,284,750 / 11,931,730 / 20,749,130 | 3,300,980 / 11,869,815 / 20,550,970 |
| Gate release to drain API return | 59,880 / 94,370 / 225,540 | 60,800 / 91,600 / 254,560 |
| Gate release to drain-thread join | 94,620 / 155,015 / 299,630 | 110,450 / 150,665 / 314,860 |
| A-read completion to B-read completion | 8,467,880 / 26,408,115 / 44,307,550 | 8,751,590 / 26,314,830 / 43,904,430 |

The source `kernel_read` routes a kernel buffer through the file's
`read_iter` (`kernel/fs/read_write.c`). `anon_pipe_read` copies the bytes and
advances buffer offset/length under the pipe mutex (`kernel/fs/pipe.c`).
`__cancel_work_sync` removes pending work then joins the entered body;
`flush_work` waits for the last queued instance (`kernel/kernel/workqueue.c`).
No inverse pipe operation occurs in these work APIs. Inference from source
and measurements: callback cancellation alone cannot roll back completed
pipe consumption; a component switch must preserve that progress and its
source-defined remaining effects rather than assume an empty effect history.

The referenced drain-task fields immediately after `kthread_stop` are
`(__state,on_cpu)=(0,1)` in 14 cases, `(128,0)` in eight and `(128,1)` in two.
All become `(128,0)` in the later observation. Separate field reads are
telemetry, not atomic execution snapshots or instruction traces. The native
join settles `threadfn`/work obligations here; it does not establish that
all subsequent compiled kernel exit code would already be quiescent.
See the [existing exit-boundary lesson](../../../../../archive/lessons/px1-user-thread-join-kernel-exit.md).

## Every raw attempt and extraction repair

Both created result directories are covered here and in the adjacent CSV.
Compressed raw is retained; no raw was deleted before publication.

| Raw directory | Evidence | Gzip files / bytes |
|---|---|---:|
| `results/px1-work-prefix-cancel-20261010a/` | Interrupted host attempt; no guest evidence | 5 / 1,589,126 |
| `results/px1-work-prefix-cancel-20261011b/` | Completed KVM guest and failed/repaired extraction | 7 / 35,273 |

Attempt A started on October 10. On resumption October 11, its runner and
build processes were absent, with no recorded exit status. A native module
binary existed; no client binary, console, command record or summary existed.
The build log and runner log were empty. This establishes interrupted
or incomplete orchestration, not an observed compiler rejection, successful
client build or guest execution. Its cause is unestablished. Raw retains
`interrupted-work.tar.gz` (the private temporary module/build/root tree),
`interruption.json.gz`, empty `build.log.gz` and `runner.log.gz`, and host
identities captured on resumption (not measurements of the earlier build).
The CSV retains that status with zero completed guest cases.
The archived module source matches the published source; no fixture change
was needed before attempt B.

Attempt B completed normally on October 11. Its raw files are
`console.log.gz`, `build.log.gz`, `commands.json.gz`, `summary.txt.gz`,
`runner.log.gz`, `host-identities.txt.gz`, `extraction-attempt.json.gz`.
Build logs are empty diagnostics; the console has client 24-case pass,
module 24-case pass at 5.638972 s, `PX1_EXIT=0`, no WARNING/Oops/BUG.

The guest switched to `kvm-clock` at 0.615594 s. An input-device notice
at 1.275971 s split case 0's `observe_begin_ns` **inside its numeric value**.
The first host extractor had accounted for the three clock notices below
but missed this one; its field-count assertion saw 239 rather than 240
pairs and failed. The raw diagnostic summarizes the observed traceback and
cause; it is not a verbatim archived traceback. The exact new insertion
was identified in the unchanged full console and added to the parsing copy.

Three clock notices split case 1: inter-CPU TSC skew at 1.422228 s,
CPU1/CPU0 cycle comparison at 1.423023 s, and TSC watchdog instability at
1.423023 s. They interrupt `observed_work_calls` and
`observed_work_returns`. All four exact CRLF fragments are retained as JSON
in the CSV. Extraction checks their case and immediate neighbor bytes,
removes each once only in its parsing copy, and verifies all original fields,
waits, byte histories and timestamps. The console remains unchanged.
No guest rerun was needed for this host parsing repair. Timing observations
are not hard switching bounds, ordinary-call cost or compiled-runtime costs.

The extractor was replayed to a temporary CSV and compared byte for byte;
Python syntax, scoped whitespace and compressed evidence were checked before
publication. The native source has not changed since the successful guest.

## What this establishes and next question

This bounded Linux control establishes completed-prefix preservation and
different pending-successor effects under these two real APIs. It supplies
no migration, inverse transaction, general deduplication, real code unmapping
or automatic compiler lowering. Joins and retained source progress remain
separate obligations under design P4/P5.

Next: does permanently disabling this running work item reject later timer
submissions while preserving the consumed prefix?
