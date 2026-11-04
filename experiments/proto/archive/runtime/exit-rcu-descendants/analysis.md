# Task death and an RCU grace period leave queued code reachable

## Question and setup

The [exit-release control](../user-join-exit-release/README.md) showed a
callback still executing after user join and an ordinary RCU grace period.
This follow-up asks what remains after that worker really switches out:
one queued RCU callback, or a callback that queues more callbacks.

A small native C module exposes a controller and a test file. One C++
thread calls `unshare(CLONE_FILES)`, opens the file, publishes its TID and
waits for a one-byte trigger. The parent verifies the fd is absent from its
own table (`F_GETFD=-1`, errno 9), and the module retains the actual task.
The worker returns without closing the file. Native final file cleanup
invokes `.release`, which records the same TID, NULL `mm`, `PF_EXITING`,
then calls `call_rcu` for node zero. No wait function or kernel source is
substituted. The controller's open file retains the module while callbacks
run; RCU queuing itself is not assumed to pin a module.

There are 36 cases: depth 1/2/4 × hold 0/3/20 ms × repeat 0–3. A callback
records its CPU/context and payload, queues the next node if any, writes
an end marker and increments a finished counter immediately before its
C return. Static storage holds four distinct `rcu_head` objects; no node
is reused within a chain. No callback sleeps, spins waiting for the parent,
or changes normal RCU execution. This is a finite producer chain, not a
model of every possible registration or a prototype runtime API.

The parent joins once, then waits for the retained task to enter
`TASK_DEAD`, read before acquiring `on_cpu=0`. The source argument and
limits are the [preceding analysis](../user-join-exit-release/analysis.md):
this worker's final schedule cannot resume its exit frame, while later
scheduler cleanup on another CPU and queued callbacks remain separate.
It executes `synchronize_rcu()`, holds, executes one `rcu_barrier()` and
records counts. More barriers run until the full finite chain has marked
completion, followed by an unconditional extra barrier: a marker written
before C return alone cannot justify reclaiming the callback's code or
storage. Only then does the client finish the case and reuse storage.

## What ran, including the build failure

Exactly two results directories were created:

| Raw directory | Outcome |
|---|---|
| `results/px1-exit-rcu-descendants-20261010a/` | Native Kbuild fails, make exit 2; no guest |
| `results/px1-exit-rcu-descendants-20261010b/` | Native KVM passes 36 cases, 84 callbacks; guest `PX1_EXIT=0` |

Run A names its private helper `barrier(void)`. Linux
[compiler.h](../../../../../kernel/include/linux/compiler.h) defines the
function-like `barrier()` macro. GCC reports five error notices, starting
with `macro "barrier" passed 1 arguments, but takes just 0`, then rejects
the declaration and three uses as expressions. The original source,
complete build log, runner traceback and failure metadata remain
compressed. The repair only renames that helper and its three calls to
`drain_barrier`; no Linux macro is undefined or changed. This repeats the
[existing header-macro lesson](../../../../../archive/lessons/linux-current-macro-is-not-a-local-variable.md).

The unchanged [focused runner](../rcu-function-switch/run.py) uses native
Kbuild and static C++17, then QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. It reads the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. The temporary
initrd contains only the small module/client and BusyBox. No canonical
IR, BTF or image was copied. No whole-image batch ran.

The actual guest is **Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC**, built **Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu
**13.3.0-6ubuntu2~24.04.1**, GNU ld **2.42**. Recorded host tools are
GCC/G++ 13.3.0, ld 2.42 and QEMU **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. The successful build, runner and
extraction finish without another failure; the guest reports zero case
errors, 36 cases and 84 callbacks. No WARNING/Oops/kernel BUG appears.
This is native Linux, with no verifier load, eBPF execution, function
replacement or code retirement.

## Measured results

Every root is queued before the measured grace period begins. In all
36 final-task and post-grace snapshots, enqueued=1 and started=finished=0.
The eventual root invocation timestamp is after the grace-period end in
all 36 cases. All 84 callback invocations begin after that end. This is
actual deferred execution, not merely an interpretation of sampled counters.
All 48 descendants are queued after the worker's terminal snapshot.

| Chain depth | Hold ms | Cases | Incomplete after grace | Incomplete after first barrier | Total barriers per case, including final extra |
|---|---:|---:|---:|---:|---|
| 1 | 0 | 4 | 4 | 0 | 2 |
| 1 | 3 | 4 | 4 | 0 | 2 |
| 1 | 20 | 4 | 4 | 0 | 2 |
| 2 | 0 | 4 | 4 | 4 | 3 |
| 2 | 3 | 4 | 4 | 4 | 3 |
| 2 | 20 | 4 | 4 | 0 | 2 |
| 4 | 0 | 4 | 4 | 4 | 5 |
| 4 | 3 | 4 | 4 | 4 | 4–5 |
| 4 | 20 | 4 | 4 | 0 | 2 |

The first barrier completes every single-callback case. It leaves the
two-callback chain with only one finished callback in eight cases. The
four-callback chain has only one finished in six cases, two in two cases,
and all four in four cases. Across 16 incomplete cases, 30 callback
invocations start after the first barrier returns. There are 102 measured
barriers across the cases; final enqueued/started/finished counts equal
depth in every case, with every payload correct.

The 84 callbacks observe softirq mask 256, `in_task=0`, preemption count
257 and IRQs enabled. They execute on CPUs 0/1/2 with counts 75/8/1.
These are this native callback execution's context readings, not a generic
permission to sleep or a universal placement contract. Counters and
intermediate fields are separately sampled; the final event table is
copied after the chain has stopped producing and its callback drain has
completed. Post-user-join task pairs are retained independently: 22
`(128,0)`, 12 `(0,1)` and two `(128,1)` before waiting for terminal state.
They are not an instruction trace or a general snapshot primitive.

Elapsed samples, minimum / median / maximum in ns (12 samples per row):

| Interval | Depth | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| Grace period | 1 | 3,409,420 | 4,162,730 | 6,507,700 |
| Grace period | 2 | 3,290,830 | 3,942,790 | 4,439,540 |
| Grace period | 4 | 3,284,570 | 4,091,035 | 4,333,410 |
| First barrier | 1 | 1,010 | 448,670 | 5,870,220 |
| First barrier | 2 | 840 | 1,672,735 | 4,963,360 |
| First barrier | 4 | 1,170 | 2,810,380 | 4,909,790 |
| First barrier start to final drained sample | 1 | 1,260 | 449,575 | 11,840,710 |
| First barrier start to final drained sample | 2 | 1,090 | 7,668,265 | 10,933,490 |
| First barrier start to final drained sample | 4 | 1,560 | 17,419,295 | 22,896,500 |
| Exit release start to last callback end marker | 1 | 5,079,360 | 7,956,945 | 10,411,350 |
| Exit release start to last callback end marker | 2 | 11,156,130 | 14,514,460 | 15,165,090 |
| Exit release start to last callback end marker | 4 | 23,110,690 | 26,450,890 | 27,093,980 |

These combine native queueing, scheduling, observer work and the holds.
The guest switches to `kvm-clock` at 1.084028 s and retains a watchdog
remote CPU 3 read timeout at 3.138604 s. Two BusyBox stack-depth messages
are informational. No latency bound or compiled-runtime cost is inferred.

## Source explanation and what it teaches

[call_rcu](../../../../../kernel/kernel/rcu/tree.c) guarantees invocation after
a full grace period and explicitly permits reposting from a callback.
A grace-period wait does not wait for all callback invocations. The
measured root queues before, and runs after, the parent's grace-period
wait. [rcu_barrier](../../../../../kernel/kernel/rcu/tree.c) waits for in-flight
callbacks by placing a barrier callback after each CPU's preceding
callbacks. A preceding callback can queue another callback after that
barrier has been placed; the first barrier does not close such a producer.
Its contract is not a recursive closure over future registrations.

Retirement therefore needs to close external entry producers and account
for internal callback-to-callback producers, then drain the resulting
effects. This control deliberately allows a finite chain, and so observes
additional drain work rather than implementing producer shutdown. An
unbounded rearm cycle would require a different shutdown protocol; the
bounded cases are not a liveness proof. Nor does task death erase a queued
code pointer. This extends the [effect-ledger lesson](../../../../../archive/lessons/effect-ledger-retirement.md)
without changing product rules, verifier semantics or budgets.

## Evidence and exact serial recovery

[measurements.csv](measurements.csv) is 31,267 bytes: 50 records and 155
union columns. It retains all 125 original source fields in each of 36
cases, both guest verdicts, totals, nine depth/hold groups, the build
failure with all five diagnostics and the exact console insertion.
Derived counts use the final callback timestamps and sampled stage counts.
The extractor checks the complete input matrix, identities, task boundary,
source ordering, callback contexts/payloads, every measured barrier and
the final barrier after the last end marker. It does not assume a single
barrier covers future descendants.

Inspection of the complete console before extraction found the watchdog
notice splitting case 14's `cb1_queued_ns`. The extractor removes only that
exact CRLF fragment at checked case/neighbor positions in a parsing copy.
The full notice remains JSON-encoded in its own CSV row and unchanged in
raw. The line-filtered runner summary alone omits the continuation and
cannot supply the full case. No broad filter or guest rerun was used for
extraction.

Run A retains five gzip files, 3,820 bytes: build log, original source,
runner traceback, failure metadata and host identities. Run B retains six,
35,761 bytes: complete console, commands, build, runner, summary and host
identities. Both raw directories are covered by this analysis and adjacent
CSV. Duplicate plaintext is removed only after publication; all eleven
compressed files remain.
