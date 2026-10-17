# Changing a pipe ring while one native write sleeps

The next question from [occupied-ring shrink rejection](../pipe-ring-shrink-rejection/README.md)
is answered by the corrected 48-case native KVM run. Growth lets the original
write finish before any reader drain. Failed shrink and same-size replacement
leave its original wait entry present until a read frees a buffer slot.
Same-size replacement also records a wake/recheck through an additional
voluntary context switch, even though the pipe remains full.

## Execution evidence

This analysis and adjacent [measurements.csv](measurements.csv) cover both
raw directories created:

- `results/px1-sleeping-pipe-ring-resize-20261010a/`: native build passes,
  first guest fails the probe's final `one-native-write` check before emitting
  any case record; original module/client sources are retained.
- `results/px1-sleeping-pipe-ring-resize-20261010b/`: native build passes,
  corrected probe completes the 48-case matrix, module result and zero exit.

The CSV has one first-run guest-failure record, four console-reassembly
records, 48 corrected cases, client result, module result and derived totals:
56 records, 36,856 bytes, below 1 MB. Each case retains all 178 emitted
integer fields and five derived fields; the union has 202 columns. The first
run supplies no completed case rows, client total or module result; none is
inferred as a measured verdict.

| Retained gzip file | Failed first run bytes | Corrected run bytes |
| --- | ---: | ---: |
| `build.log.gz` | 60 | 60 |
| `commands.json.gz` | 415 | 412 |
| `compiler-qemu.txt.gz` | 428 | 428 |
| `console.log.gz` | 8,971 | 17,914 |
| `summary.txt.gz` | 112 | 8,361 |
| `first-failed-client.cpp.gz` | 2,694 | — |
| `first-failed-probe.c.gz` | 2,903 | — |
| Total | 15,583 | 27,175 |

All twelve compressed raw files are retained, totaling 42,758 bytes.
Uncompressed command/summary duplicates are removed only after this analysis
and CSV are pushed and equality with the compressed versions is checked.

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) uses configured
Kbuild for the native module and a static C++17 client, then directly boots
the existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` with
QEMU `-enable-kvm -cpu host -smp 4 -m 512`. The temporary small initramfs
contains BusyBox, module and client. Canonical IR, BTF and kernel images are
not copied. No whole-image batch or BPF verification runs.

Both consoles identify `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
SMP PREEMPT_DYNAMIC, Sat Oct 3 23:25:12 UTC 2026. The dirty suffix is retained.
Host tool identities are GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1),
GNU ld 2.42 and QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18). Native module
taint appears at guest times 1.938670 and 2.290649.

The consoles switch to kvm-clock at 1.227840 and 1.015701 respectively, with
no later clock source change. Both report switching the default tracing
clock to global (1.641271 and 1.858101). The corrected console additionally
reports TSC instability due to inter-CPU skew at 2.655444–2.660524. Those
notices remain in raw and the extract. Timings use user `CLOCK_MONOTONIC`
and kernel `ktime_get_ns`, not raw TSC or the tracing clock. Positive,
ordered timestamps do not establish clock accuracy or a latency bound.
Neither console contains WARNING, Oops or kernel BUG.

## The first probe failure

The first guest prints `PX1_FAIL stage=one-native-write errno=16` and
`PX1_EXIT=1`. The first assertion occurs after the observer joins the worker.
Its native pipe shrink had returned `EBUSY`; that explains the stale client
`errno=16`, which is not a measured error from the worker write.

Source diagnosis: the worker used `complete(&done)` to notify the observer.
`JOIN` then called `wait_for_completion_timeout`, consuming that single
private token, and immediately called `completion_done`. Its joined snapshot
therefore described an empty token count as incomplete work. The source
increments the aggregate error on that condition, causing the client check
to fail. The failed console does not emit the individual snapshot fields;
this internal explanation is source-derived rather than a recovered raw
counter. It is a probe synchronization failure, not a measured Linux pipe
failure.

Both terminal notification sites now use `complete_all(&done)`. This private
probe event intentionally means permanent worker completion, so repeated
observation and the growth path's early wait do not consume it. Each new case
initializes it only after the previous worker has actually joined through
`kthread_stop_put`. The observer separately measures the real pipe wait queue;
`completion_done` is not used to count waiters on either queue. The native
pipe operation, wait function and resize code are unchanged. The corrected
run passes all cases. The original client is identical; the archived module
and final module differ only at those two notification calls.

## Exact console reconstruction

Four intact notices interrupt machine-readable output:

| Run / record | Split point | Exact retained notice |
| --- | --- | --- |
| First failure | `stage=o` + `ne-native-write errno=16` | Client 73 stack depth, 1.994795, 13,536 bytes left |
| Corrected case 2 | `joined_observed_ns=219` + `0116310 resize_r` | TSC unstable due to inter-CPU skew, 2.655444 |
| Corrected case 2 | `resize_r` + `equested=4096 re` | CPU0 8581360848 < CPU2 8581361354 cycles, 2.657945 |
| Corrected case 2 | `re` + `size_result=-1 resize_errno=16` | TSC unstable due to watchdog, 2.660524 |

The extractor removes only those exact observed fragments from its parsing
view, preserving all original digits and labels. Each full fragment,
including CRLF, is retained as a reversible JSON string in CSV. Compressed
raw bytes are unchanged. Unknown insertions and duplicate field names fail
extraction; no missing values are invented.

## Setup and observations

Each case uses one ordinary pipe with an 8,192-byte, two-slot ring and one
native kernel thread issuing one real `kernel_write`. Zero-progress cases
prefill two `#` pages from the client, then the worker attempts a one/seven-byte
tail. Partial-progress cases start empty: the worker writes two `Q` pages
and then sleeps trying to write its one/seven-byte tail. The parked queue
contains both full pages in either case; the worker is `TASK_INTERRUPTIBLE`,
off CPU, with exactly its own entry on the real pipe write wait queue.

The client requests 4,096 bytes (rejected shrink), 8,192 bytes (same-size
replacement), or 16,384 bytes (growth). It observes the resized state, holds
for 3/20 ms, and observes again. For shrink/same-size cases it then reads one
full page to free a slot. Growth cases perform no such read. After joining
the original worker, the module releases its temporary file references;
the client closes the writer and drains the complete history through EOF.
Two progress states × three paths × two tail lengths × two holds × two
repetitions give 48 cases, 16 per path.

The observer compares wait-entry, function, ring, page and operations
addresses only as saved integers. It holds the pipe mutex or wait-queue spin
lock for the corresponding observations, takes no page references and edits
no native fields. The entry identity is checked only while the original
worker is still waiting; its saved address is never dereferenced after exit.
Original pages remain queued or cached for the comparisons. After a read
frees the first full page in non-growth cases, native cache reuse gives that
same page to the tail buffer. No identity is asserted after final close.

| Corrected result | Rejected shrink | Same-size replacement | Growth |
| --- | ---: | ---: | ---: |
| Cases | 16 | 16 | 16 |
| Resize result | `EBUSY` | 8,192 | 16,384 |
| Array pointer changes | 0 | 16 | 16 |
| Still waiting with original entry after hold | 16 | 16 | 0 |
| Additional voluntary switches by resized snapshot | 0 each | 1 each | 0 or 1 |
| Original write completes before any reader drain | 0 | 0 | 16 |
| Reader bytes needed before joining | 4,096 each | 4,096 each | 0 |
| Worker write entries / returns | 16 / 16 | 16 / 16 | 16 / 16 |

Each initial ring has head/tail 2/0, two pages, 8,192 queued bytes and observed
per-user accounting two. Rejected and same-size requests keep these counts;
successful same-size replacement changes the array address. Growth changes
capacity/accounting to four and, after the resumed write, has head/tail 3/0
and three buffers. Its first two pages/ranges/methods remain intact. Non-growth
cases reach head/tail 3/1 after the releasing read and tail write, with the
second full page followed by the reused first page holding the tail.

All 48 workers enter and return from their one requested `kernel_write` once.
All return the requested one/seven bytes or 8,193/8,199 bytes. In 24
partial-progress cases the two already-produced `Q` pages appear exactly
once. All histories match, totaling 393,408 returned bytes, 48 EOFs and zero
errors. Counter instrumentation records the worker call, not the separate
client prefill writes.

## Timings and interpretation

Values are observed minimum / median / maximum ns across 16 cases per path.
Initial capacity setup is excluded. Resize-to-return starts immediately before
`F_SETPIPE_SZ`; it includes scheduling until the original worker write returns.
Release-to-return starts immediately before the read that frees a slot.

| Interval | Rejected shrink | Same-size replacement | Growth |
| --- | ---: | ---: | ---: |
| Resize syscall | 1,040 / 1,280 / 4,990 | 16,790 / 21,185 / 46,070 | 2,420 / 19,040 / 62,300 |
| Resize to worker return | 3,148,050 / 11,747,050 / 20,493,990 | 3,312,390 / 11,877,330 / 21,989,940 | 19,150 / 47,870 / 244,570 |
| Releasing read to worker return | 45,310 / 74,360 / 212,810 | 33,710 / 75,755 / 190,030 | No releasing read |
| Whole worker write | 3,254,660 / 11,831,755 / 20,549,460 | 3,384,010 / 12,024,275 / 22,025,850 | 92,840 / 169,675 / 478,860 |
| Final drain to EOF | 3,380 / 4,610 / 263,920 | 3,090 / 4,060 / 14,430 | 5,820 / 12,540 / 137,480 |

The intentional 3/20 ms holds contribute to the first two paths' write times;
they are not intrinsic replacement latency. Same-size voluntary switches
are consistent with the source's unconditional successful-resize wakeup and
recheck, not a direct count of wake callbacks. No universal scheduling bound,
causal performance advantage or compiled-call overhead follows.

## What it teaches and limits

[`pipe_resize_ring`](../../../../../kernel/fs/pipe.c) replaces the array and wakes
writers after every successful resize, including unchanged capacity; rejection
returns before that wake. The native write loop rechecks live capacity/head/tail
and allocates buffers after the wait, preserving its iterator and completed
prefix. An entered write therefore need not be restarted to use the new ring.
Inference for the runtime: preserving whole-call code identity must still
preserve Linux's live object reads and wake/recheck ordering; remembering an
obsolete buffer array across this wait would miss a source lifetime boundary.
This fits [design faithful waits and switching](../../../../../docs/design.md#safety).

This experiment changes a child buffer array, not the parent pipe layout or
code version. It keeps one writer and unchanged resident native methods. It
does not show BTF migration, verified wait reconstruction, arbitrary competing
writers, code retirement, RCU quiescence or eBPF replacement. A wake effect
is not undone by preserving queued data. The next question is whether restoring
the old capacity after growth fails once the resumed writer has used new slots.
