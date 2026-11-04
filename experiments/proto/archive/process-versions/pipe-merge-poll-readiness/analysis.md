# Native pipe polling measures free slots, not every possible write

## Question and smallest setup

Follow [the fresh-writer control](../pipe-fresh-writer-merge/README.md) with
actual `poll(..., timeout=0)` calls on two native file descriptions. The
original remains blocking; the second is reopened through `/proc/self/fd/`
with `O_NONBLOCK`. Observations establish distinct `struct file` objects,
shared pipe and operations, original flags 1 and fresh nonblocking state.

One guest executes 24 cases: older write size 1/7/4096, fresh request 1/7,
hold 3/20 ms, repeat 0/1. Two original full pages contain `#`. Three native
kthreads each enter one `kernel_write` of A/B/C. Controlled starts establish
three actual exclusive `wr_wait` entries in order, interruptible and off CPU.
Native `F_SETPIPE_SZ` grows two slots to four; A and B use the two added
slots. C retains its entered wait. No observer rewrites queue entries,
pipe fields or buffers; no page is pinned by the observer.

Poll both descriptors before D, snapshot `polled`, attempt a fresh D write,
poll both again, snapshot `fresh`, hold, and snapshot `held`. A first 4096-byte
read releases C; actual task joins precede the next full-ring poll. A second
4096-byte read frees a slot with no older writer remaining. Poll both and
snapshot `vacant`, close both writer descriptions, then verify the entire
byte history through EOF. Private terminal completions use `complete_all`;
the observer drops its writer reference after joining, before EOF draining.
The large ioctl input is static and serialized, preserving native frame limits.

## What ran

Only `results/px1-pipe-merge-poll-readiness-20261010a/` was created. Its
`commands.json.gz` records the unchanged [small native runner](../../runtime/rcu-function-switch/run.py):
module Kbuild against `.build/kvm-test-kernel-x86_64`, static C++17 client,
and QEMU `-enable-kvm -cpu host -smp 4 -m 512` with the existing image read
in place. No canonical image, IR or BTF was copied; no full-image batch ran.

`console.log.gz` identifies Linux **7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC**, built **Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu
**13.3.0-6ubuntu2~24.04.1**, GNU ld **2.42**. Actual host versions in
`host-identities.txt.gz` are GCC/G++ 13.3.0, ld 2.42 and QEMU **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. This is the existing native test kernel;
neither an eBPF program nor a stock-verifier load is executed here.

The guest switches to `kvm-clock` at 0.782711 s. A watchdog remote-CPU-2
read times out at 1.927712 s; the complete notice and all samples remain.
There is no later clocksource switch, kernel WARNING/Oops/BUG or guest failure
in this saved console. Scheduling and that notice prevent a latency bound.
Client and module each report 24 passing cases; guest `PX1_EXIT=0`.

## Measured result

| Observation | Cases/calls | Native result |
|---|---:|---|
| Before D: full four-slot ring, C waiting | 24 polls | 0 ready; both masks 0 |
| After D: full four-slot ring, C waiting | 24 polls | 0 ready; both masks 0 |
| After C joins: full four-slot ring | 24 polls | 0 ready; both masks 0 |
| After second read: three occupied slots | 24 polls | 2 ready; both masks 260 |
| D with B length 1/7 | 16 writes | Full 1/7-byte success, no new slot |
| D with B length 4096 | 8 writes | -1, errno 11 (`EAGAIN`) |

Mask 260 is `POLLOUT|POLLWRNORM`; both were requested. The fresh successes
append 64 bytes to B while `head=4, tail=0`, slots remain four, and C retains
the original entry/function, exclusivity and queue rank 1. Its voluntary
context-switch delta from `grown` to `fresh` is zero in all 24 cases; this
is not a wake-callback count or a proof of no unobserved transient.

`poll_usage` is zero in `parked`/`grown`, one in `polled` and every subsequent
snapshot. No added poll wait entry remains in the observed queue. Source
`do_poll` disables registration for timeout zero; this fixture measures
immediate readiness, not a sleeping poll consumer or notification delivery.

The first read allows C to allocate a buffer, leaving `head=5, tail=1` and
four occupied slots. The second read leaves `head=5, tail=2`, three occupied
slots and no waiters. All seven snapshots retain buffer offsets, lengths,
flags, reference counts, page comparisons and first-byte tags. The read
history is exactly `##` (8192 original bytes), A, B, successful D if any,
then C. All 72 older calls enter and return once with their complete size;
295,168 read bytes match, with 24 EOFs and zero history errors. Address
comparisons are used while native pipe/cached-page ownership remains live;
this is no general reclaimed-address identity claim.

Native elapsed samples in ns, minimum / median / maximum:

| Interval | Samples | Min | Median | Max |
|---|---:|---:|---:|---:|
| Fresh successful write | 16 | 1,430 | 2,865 | 6,650 |
| Fresh rejected write | 8 | 1,490 | 1,665 | 4,280 |
| Poll before D | 24 | 1,750 | 3,655 | 7,560 |
| Poll after D | 24 | 420 | 440 | 540 |
| Poll after C joins | 24 | 1,130 | 2,950 | 6,330 |
| Poll after second read | 24 | 460 | 480 | 620 |
| First read to C return | 24 | 43,770 | 73,150 | 165,420 |

These include clocks, syscall cost and scheduling. Different preceding work
and timing positions prevent treating the poll interval differences as a
causal optimization, cold/warm decomposition or compiled switching cost.

## Extraction failure, repair and retained data

The first host extraction exited 1: row 0 had 302 of 484 fields before an
input-device printk split `held_buffer1_len`. Row 1 was also split inside
`hold_end_ns` by the watchdog. The guest already passed all cases. Before
repair, `first-extract.py.gz` preserves the unchanged failing extractor;
one diagnostic replay exits 1 and saves the actual traceback in
`extraction-failure-replay.log.gz`. `extraction-failure.json.gz` summarizes
the initial tool failure separately; it does not claim its initial traceback
was captured verbatim. The CSV retains both failed host attempts, neither
classified as a failed Linux operation. No guest or measured code was rerun.

A later host documentation check exited 1 before staging: it expected 14
lines in the owned serial-lesson append, which actually contains 13. Its
ownership-prefix checks had passed. The unrelated numeric line-count
condition was removed; exact owned-addition comparisons remain. The tool
output and condition are retained in `documentation-check-failure.log.gz`
and `documentation-check-failure.json.gz`, with a separate CSV failure row.
No dependent staging or commit proceeded from that failed check.

The corrected parsing copy removes exactly once:

- Case 0: `[    1.519134] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r\n`, between `held_` and `buffer1_len=4096`.
- Case 1: `[    1.927712] clocksource: Watchdog remote CPU 2 read timed out\r\n`, between `hold_end` and `_ns=1175721650`.

Raw is unchanged. Exact fragments, JSON-encoded including CRLF, occupy two
separate CSV records. No general printk filter or inferred field value is
used. The corrected [extractor](extract.py) checks 24 Cartesian inputs,
484 unique source fields per case, all seven buffer/wait states, actual poll
counts/masks, one call/return per worker, ordered times and complete history.

[measurements.csv](measurements.csv) has **32 records, 523 union columns,
54,273 bytes**: 24 complete cases and their derived intervals, two exact
serial insertions, client/module/derived totals, two host extraction failures
and one host documentation-check failure.
It covers the only raw directory. The ten gzip files total **38,230 bytes**:
build, commands, console, host versions, summary, first extractor, replay
traceback, extraction failure metadata, documentation-check output and
metadata. Raw is retained. Only duplicate uncompressed
commands/summary may be removed after this analysis and CSV are pushed.

## What it teaches and limits

In [native pipe_poll](../../../../../kernel/fs/pipe.c), write readiness tests
`!pipe_full(head, tail, max_usage)`. It does not inspect the last buffer's
merge flag, offset or unused page space. [anon_pipe_write](../../../../../kernel/fs/pipe.c)
can append on its initial small-merge path even when this slot predicate is
false. An older entered writer resumes the allocation/wait loop, already
past that merge attempt. These source paths explain the three measured
behaviors without treating any one predicate as a complete progress oracle.

`pipe_poll` also writes `poll_usage=true`; native write later uses it to
decide reader wakeups. Compilation and migration must preserve this source
state as well as visible readiness. Replacing poll's slot predicate with
byte room could change observed masks; preserving only that predicate when
restarting a wait could change which write progresses. The eventual compiled
runtime needs source-specific continuation, state and wait ownership under
[Design P3/P4/P5](../../../../../docs/design.md#safety), with unchanged verifier
obligations. This prototype implements no such product rule.

Native code remains resident. There is no component replacement, BTF
migration, RCU retirement, entry restart, blocking-poll wake measurement,
eBPF admission, fairness guarantee or exhaustive concurrency proof. The
[readiness lesson](../../../../../archive/lessons/px1-pipe-poll-slot-readiness.md) records
the distinct progress/readiness trap; the existing [serial lesson](../../../../../archive/lessons/interleaved-serial-records.md)
records this reporting recurrence. Next: observe an actual sleeping poll
consumer while a fresh merge progresses without freeing a slot.
