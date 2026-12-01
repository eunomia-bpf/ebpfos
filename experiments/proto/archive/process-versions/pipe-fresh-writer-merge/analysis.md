# Fresh entry versus a retained pipe wait

Two real native KVM guests each pass 24 cases. Their raw is under
`results/px1-pipe-fresh-writer-merge-20261010a/` and
`results/px1-pipe-fresh-writer-merge-20261010b/`.
[measurements.csv](measurements.csv) has 61 records, 372 union columns and
68,523 bytes: 48 complete cases, four exact serial-message records, six
result/derived-total records and three host check failures. Each case retains
all 336 emitted integers, plus derived intervals and wait observations.

## Setup and identities

The unchanged [native runner](../../runtime/rcu-function-switch/run.py) builds the module
with native Kbuild and the static C++17 client with GCC/G++ 13.3.0
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`). QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) uses `-enable-kvm -cpu host -smp 4 -m 512`,
reading the existing image in place. Both guests identify Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC, built October 3
2026 at 23:25:12 UTC with GCC 13.3.0/GNU ld 2.42. This dirty native image
is separate from the canonical stock admission image. No BPF program loads;
there is no stock verifier, compiled switching, retirement or WK admission
claim. No kernel or product source is changed, and no image/IR/BTF is copied.

Each fresh pipe has two full 4,096-byte anonymous `#` pages and ring capacity
two. The observer starts A, B and C in order, each issuing one `kernel_write`.
It waits for every started task to have a real exclusive `wr_wait` entry,
interruptible state and `on_cpu=0` before starting the next. The real
`F_SETPIPE_SZ` grows the ring to four. A/B finish using one new buffer each;
C retains its original wait. Cases cover old length 1/7/4,096 × fresh length
1/7 × hold 3/20 ms × two repetitions.

Before starting workers, the client opens `/proc/self/fd/<writer>` with
`O_WRONLY|O_NONBLOCK`. The observer confirms a distinct `struct file`, the
same pipe pointer and operations, an original blocking file and a fresh
nonblocking file. Its temporary `fget` reference to the fresh file is released
immediately. This makes D a bounded native user-write attempt without changing
the original callers' flags. The original file still reports flags one after
D. The fresh descriptor is closed after the attempt; the original writer
remains open until all three workers actually join.

Five snapshots are parked, grown, fresh, held and joined. Pipe/buffer state
is read under the pipe mutex, and the wait list under its spinlock. Those
separate observations describe sampled stable states after the fixture's
waits; they are not a general atomic snapshot of native execution. Local
page mappings read queued buffer tags without pinning pages. Saved page/entry
addresses are integer comparisons while native queue/cache/task ownership
keeps them live; no identity claim follows a free. The observer writes no
pipe, wait or page fields. Private completion events are persistent;
`kthread_stop_put` joins actual thread returns. Its writer-file reference
is released after joins and before the client's final EOF drain.

## Measured behavior

The following holds independently in each guest, with eight cases per row.

| Old request | Fresh result | Slots before/after D | Last buffer length after D | Retained C waits | Bytes / EOFs |
|---|---|---|---|---:|---:|
| 1 byte | all eight append 1/7 bytes | 4 / 4 | 2 or 8 | 8 | 65,592 / 8 |
| 7 bytes | all eight append 1/7 bytes | 4 / 4 | 8 or 14 | 8 | 65,736 / 8 |
| 4,096 bytes | all eight `-1`, errno 11 (`EAGAIN`) | 4 / 4 | 4,096 | 8 | 163,840 / 8 |

Head/tail stay four/zero across D and hold, with ring/max-usage/accounted
counts four. The queued first two pages remain full `#` buffers; A's length
stays fixed. Only B's queued length increases in the sixteen merge cases.
Flags remain anonymous merge flag 16, offsets zero and reference counts one.
All 24 C entries keep their original pointer, function, exclusive flag,
interruptible state and off-CPU observation through D and hold. Their rank
is one after A/B leave. Every grown-to-fresh C voluntary-switch delta is zero;
that is a sampled scheduling count, not an instrumented count of wake calls.

After a read removes one original page, C finishes its original call.
Joined snapshots have head five, tail one and four buffers: second original
page, A, B (including D where successful), C. C reuses the first original
page from the native pipe cache. Every original call enters and returns
once with its full length. The client checks every byte, including D's
position before C, then closes the writer and drains to actual EOF.
Per guest: 72 original calls, 24 fresh attempts, 16 merges, eight rejections,
64 fresh appended bytes, 295,168 read bytes and 24 EOFs. Across both guests:
144 original calls, 48 fresh attempts, 590,336 bytes and 48 EOFs, with zero
history errors. The separate records preserve each run's timing rather than
treating their differences as a compiler delta.

Eight samples per cell below, minimum / median / maximum ns.

| Run / old length | Fresh user write | Freeing read to C return |
|---|---|---|
| a / 1 | 2,040 / 3,580 / 5,100 | 28,990 / 47,855 / 161,770 |
| a / 7 | 2,100 / 3,105 / 3,610 | 45,130 / 51,630 / 164,010 |
| a / 4,096 | 1,380 / 2,250 / 3,800 | 33,710 / 52,950 / 69,450 |
| b / 1 | 1,790 / 2,305 / 6,740 | 49,500 / 67,585 / 828,980 |
| b / 7 | 1,860 / 3,135 / 5,130 | 48,060 / 90,630 / 152,900 |
| b / 4,096 | 1,390 / 1,650 / 5,760 | 49,010 / 64,810 / 209,510 |

Fresh-write intervals bracket the actual user `write`, including syscall and
clock overhead. Read-to-C intervals start before the freeing read and end
after the native worker's return; they include reading, wake/recheck and
scheduling. All holds exceed their requested duration. The complete resize,
write, hold, read and drain timestamps, including outliers, remain in CSV.
Run a selects `kvm-clock` at 0.617496 and reports a remote-CPU-3 watchdog
timeout at 2.420168. Run b selects it at 0.877375 and reports remote-CPU-1
timeout at 1.988931. Neither reports a later active-clock change. These
samples provide no latency bound, isolated instruction price or speed claim.

## Source explanation and lesson

The inspected native `kernel/fs/pipe.c` attempts a small write's merge into
the last buffer before testing full-ring space in its loop. A fresh call
can complete that merge with all slots occupied. An older call that slept
inside the loop resumes its slot check/allocation path; it does not return
to the initial merge attempt. Native resize/exclusive wakeup and the
resumed writers' conditional next-writer wake explain how A/B use the two
added slots while C remains parked. The actual observations establish the
different fresh/entered behavior and D-before-C history; they do not count
individual wake callback invocations or establish general fairness.

This measured fresh-call control answers the previous
[writer-chain question](../pipe-growth-writer-chain/README.md). It extends
the existing [resize/wait lesson](../../../../../archive/lessons/px1-sleeping-pipe-ring-resize.md):
zero previous byte progress alone cannot establish equivalent entry replay
when program position selects a different allocation/merge path. No actual
entry restart, replacement version, signal/fault path, migration, RCU grace
or retired code is exercised. The next question is whether native polling
reports writable when this fresh small merge succeeds despite C's wait.

## Reporting failure, recovery and retained raw

Run a's guest passed, then the first extractor returned 1 at
`AssertionError: duplicate fields`, before creating CSV. Its input
`fresh_bytes` (1/7) and fresh snapshot's total `fresh_bytes` shared one key.
The strict pre-dictionary check caught an actual overwrite risk. The original
client/extractor, verbatim tool failure and failure metadata are compressed
under a. This repeats the [existing input/snapshot collision](../../../../../archive/lessons/case-input-snapshot-name-collision.md);
that lesson is updated rather than duplicated.

The client repair changes exactly one emitted request label to
`fresh_request_bytes`; native module and operation code stay the same.
Run b executes that corrected client and passes. The repaired extractor also
recovers a: require exactly two old labels, rename only ordered input pair
three, retain both integers and mark the case's `original_input_label`.
All 48 complete cases and the host failure are committed. The repaired
extraction passes; a fresh readback is byte-equal. No raw value is guessed
or replaced by the second run.

A subsequent full-file link check returned Python exit 1 for
`docs/lessons/sleeping-native-caller-admission.md`, a link in a concurrent
edit of the existing shared lesson. The surrounding shell continued only
with read-only status/diff commands and returned zero; no dependent staging
or commit followed the failure. Its exact diagnostic and metadata are retained
under b, with a separate CSV failure row. Final link validation covers this
prototype and its owned lesson additions. The concurrent edit is preserved;
its missing-target state at that check supplies no guest failure or authority
to overwrite the other workstream's work. Before this prototype's publication,
concurrent `d3c254802` published the other lesson edits and our initial
fresh-call paragraph; `4b0ef4b94` published our later two-line CSV-count/failure
wording. Those changes remain in HEAD. This workstream validates its own paragraph,
not the concurrent editor's other claims. Its explicit commit adds the seven
prototype files, the input/snapshot recurrence and the runtime paragraph's
final CSV-count/failure wording; it captures no remaining foreign worktree edits.

The first publication preflight then returned 1 before staging: an exact
directory-inventory assertion rejected an ignored `__pycache__` directory
created during concurrent report reads. The script, diagnostic and metadata
remain under b, with a separate CSV row. That unnecessary check is removed;
explicit file staging already excludes such generated files. The directory
is left untouched. The failed assertion prevented dependent staging/commit
calls; the corrected ownership check still requires only this workstream's changed
lesson text before committing explicit paths.

Four serial insertions are retained as full JSON-encoded fragments, including
CRLF: a's mouse message inside case 0, a's watchdog inside case 6, b's
watchdog inside case 2, and b's module result inside case 23. Exact surrounding
text and preceding index must match before removal from the private parsing
copy. The module-result verdict is separately read from unchanged raw.
Messages outside rows remain in raw without requiring reassembly. No general
kernel-message filter is used; all rows still require 336 unique integer
fields after the explicit a-label recovery and the full input/state/history
and timing checks.

Run a retains nine gzip files totaling 31,610 bytes: normal build log (60),
commands (415), tool versions (467), console (16,763), summary (7,221),
first client (3,243), first extractor (2,990), extraction failure log (242)
and failure metadata (209). Run b retains ten totaling 26,721 bytes:
build (60), commands (415), tool versions (467), console (16,926) and
summary (7,313), shared-document check log (171) and metadata (167).
Its additional publication script (939), failure log (103) and metadata (160)
retain the stopped preflight. Total compressed raw is 58,331 bytes. Plain commands/summary
duplicates are removed only after analysis and extract are pushed and their
gzip decoding is checked; the nineteen compressed files remain. Both
`results/<run>/` directories are covered by this analysis and its adjacent
CSV. No whole-image batch is run.
