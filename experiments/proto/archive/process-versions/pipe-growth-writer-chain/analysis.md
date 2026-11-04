# Native pipe growth and an exclusive writer chain

One build and one real KVM guest were run, under
`results/px1-pipe-growth-writer-chain-20261010a/`. Both pass on the first attempt;
the subsequent numerical extraction also passes on its first attempt.
[measurements.csv](measurements.csv) contains 29 records, 290 union columns
and 29,491 bytes: 24 cases, two exact serial-message records, client/module
results and independently derived totals. Every emitted integer survives
in its case row: 267 source fields plus derived intervals/counts. No failed
or interrupted attempt, missing field or discarded timing is concealed.

The unchanged [runner](../../runtime/rcu-function-switch/run.py) builds this small native
module and a static C++17 client, then boots the existing image in place with
QEMU `-enable-kvm -cpu host -smp 4 -m 512`. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63, SMP PREEMPT_DYNAMIC, built October 3
2026 at 23:25:12 UTC. The dirty native image is not the canonical stock BPF
admission image. Native Kbuild and the client use GCC/G++ 13.3.0
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`); guest linkage identifies GNU ld 2.42.
QEMU is 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`). No eBPF load is attempted,
so this supplies no stock verifier identity, admission or WK gain.

## The operation and its observation

Cases cover two/three writers × 1/7/4,096 bytes × 3/20 ms hold × two
repetitions. Each fresh pipe starts with ring/max-usage/accounted counts two,
head two, tail zero and two full anonymous pages of `#`. Each thread calls
`kernel_write` once, with A/B/C payload respectively. Threads are started
one at a time; the controller waits until every started thread has its real
exclusive entry on `wr_wait`, `TASK_INTERRUPTIBLE` state and `on_cpu=0`
before starting another. This verifies overlapping entered native operations,
rather than inferring concurrency from the VM's vCPU count.

The client grows to 16,384 bytes with the real `F_SETPIPE_SZ`. The observer
waits for the first two calls' private completion notifications and, with
three writers, for the third to remain asleep. Four snapshots are taken:
parked, grown, held and joined. Pipe fields/buffers are read under the pipe
mutex; the actual wait list is read under its spinlock. Buffer tags are read
with a temporary local page mapping. The two observations use separate locks,
and establish sampled states after the fixture's waits, not one general
atomic snapshot of Linux execution. No wake callback is wrapped or counted.

Private worker-finished notifications use `complete_all`; actual thread
returns are subsequently joined with `kthread_stop_put`. The observer drops
its writer-file reference after those joins and before the client closes its
writer/drains EOF. Its reader reference remains until FINISH. Original page,
entry and function addresses are stored as integers; no observer page pin or
pipe/wait-field mutation is made. Saved wait addresses are compared only
while the corresponding live entry remains queued. Original pages remain
owned by the queue or native pipe cache through the snapshots; no identity
claim is made after free.

## Results

| Writers | Cases | Calls returned after growth, before read | Entries remaining through hold | Calls returned after one-page read | Read bytes / EOFs |
|---|---:|---:|---:|---:|---:|
| 2 | 12 | 24 | 0 | 0 additional | 131,136 / 12 |
| 3 | 12 | 24 | 12 | 12 additional | 147,552 / 12 |

Growth replaced the ring array in all 24 cases. All grown/held snapshots
have head four, tail zero, four occupied buffers and capacity/accounted counts
four. The first two original pages retain their offsets, lengths, anonymous
merge flags 16 and reference counts one. The two new buffers are separate,
offset zero, flags 16, reference count one, and tags A/B. Their lengths are
the individual requests, even for the 1/7-byte cases. Thus two added slots
release two entered writers, rather than filling one page by merging them.
Eight cases per size hold 8,194, 8,206 or 16,384 bytes, respectively.

All 12 third writers retain the original entry/function and exclusive flag
through growth and hold, with state one and off CPU. Their queue rank becomes
one after the first two entries disappear. The parked ranks were 1/2/3 in
this controlled start order. The third original call then completes after
the read of 4,096 original bytes. Joined three-writer snapshots have head five,
tail one and four buffers: the second original `#` page, A, B and C. C reuses
the first original page from the native cache, without an extra observer
reference. Two-writer controls have head four, tail one and three buffers:
the second original page, A and B.

Every worker has exactly one call and one return with the full requested
length. The client verifies every read byte against `#`×8,192 followed by
the complete A/B/C chunks in order. It closes the writer and drains to actual
EOF in all 24 pipes. Reading the first page plus the final drain transfers
278,688 bytes; history errors are zero. The retained entry/function is a
future stored callback plus a native stack wait, not code retirement evidence.

Intervals below are minimum / median / maximum ns, with 12 cases per row.
Each case's complete timestamps and derived per-worker intervals are in CSV.
Growth-to-return starts at the user clock immediately before `fcntl` and ends
at the kernel clock after that worker's `kernel_write` return; it includes
resize, wake/recheck and scheduling. Read-to-return similarly starts before
the freeing read. It is not the duration of a wake instruction alone.

| Interval | Two writers | Three writers |
|---|---|---|
| `F_SETPIPE_SZ` | 14,810 / 18,790 / 210,710 | 17,990 / 18,615 / 67,360 |
| Growth to A return | 43,770 / 69,400 / 275,160 | 44,050 / 71,775 / 155,040 |
| Growth to B return | 71,650 / 104,860 / 722,860 | 79,950 / 101,245 / 320,240 |
| Read to C return | no C | 34,640 / 58,240 / 120,210 |
| One-page read | 2,990 / 6,365 / 42,990 | 19,980 / 27,800 / 44,840 |
| Final drain | 2,510 / 5,950 / 59,200 | 3,450 / 5,710 / 20,000 |

The guest selects `kvm-clock` at 0.616777; no later active-clock change is
reported. At 2.416466 it reports “Watchdog remote CPU 3 read timed out”.
All hold measurements exceed their requested 3/20 ms. The watchdog,
instrumentation, scheduling and virtualization prevent a latency bound,
causal CPU attribution or a product call-cost claim. Voluntary context-switch
counts are retained but are not counted wake callbacks or proof that no
unobserved wake/recheck occurred during a hold.

## Source explanation and implications

In the inspected native `kernel/fs/pipe.c`, `pipe_resize_ring` wakes writers
after a successful replacement. `anon_pipe_write` sleeps with
`wait_event_interruptible_exclusive`; after waking it reacquires the pipe
mutex and rechecks the live head/tail/capacity in its loop. A resumed writer
sets `wake_next_writer`; at exit a full pipe suppresses the next wake, while
remaining space permits it. This explains the measured two-return chain
and remaining third entry. Because the probe does not count wake functions,
this is a source explanation consistent with the states, rather than a
measured count of exactly two wake callback invocations.

The small-write merge attempt is above that loop. Each parked call already
failed to merge into the original full last page. After growth, it resumes
the allocation loop and uses its own buffer. Preserving that continuation
therefore matters even when zero bytes were committed before sleeping:
starting again at entry could retry merging against newly available last-page
space. The experiment has not executed such a restart; that changed-path
consequence is a source-derived hypothesis. A fresh small writer arriving
while the third remains asleep is the next discriminating control.

This extends the existing [ring-resize wake/recheck lesson](../../../../../archive/lessons/px1-sleeping-pipe-ring-resize.md).
No new lesson or index entry duplicates that problem. The observations do not
establish general writer fairness, arbitrary mixed-size behavior, in-flight
signals/faults, BTF migration, rollback, RCU quiescence, compiled waits,
live replacement or old-code retirement. No product path, whole-image batch
or canonical asset copy is involved.

## Retained raw and extraction

The raw directory contains five compressed files:

| File | Bytes | Meaning |
|---|---:|---|
| `build.log.gz` | 60 | successful native build log, empty decoded output |
| `commands.json.gz` | 416 | actual build/client/initrd/KVM command arguments |
| `compiler-qemu.txt.gz` | 467 | observed tool versions |
| `console.log.gz` | 15,507 | complete serial output, including all notices |
| `summary.txt.gz` | 6,277 | runner's PX1-line selection, not complete evidence |

Total compressed raw is 22,727 bytes. Plain `commands.json` and `summary.txt`
duplicates are retained until this analysis and CSV are pushed, then removed
only after checking they decode identically. The five gzip files remain.

A mouse-registration message at 1.270460 interrupts case 0's
`received_bytes=8194`; the watchdog message interrupts case 7's
`joined_done_mask`. The extractor removes only those two exact observed
fragments from its private parsing copy, requiring matching surrounding
text and the correct preceding case number. Each full fragment, including
CRLF, is JSON-encoded in its own CSV record. Raw serial bytes remain unchanged;
no digits are guessed and no general kernel-message filter is used. Every
reassembled row must still have 267 distinct integer fields, the complete
Cartesian inputs, exact buffer/wait states, one-call results, ordered timing
and history totals. A fresh CSV readback is byte-equal to the committed
extract. Extraction verifies this bounded fixture, not a general OS proof.
