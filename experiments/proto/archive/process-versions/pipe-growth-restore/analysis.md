# Capacity restoration after pipe growth keeps newly completed output

The next question from [sleeping pipe ring resize](../sleeping-pipe-ring-resize/README.md)
is answered by the corrected 36-case native KVM run. The reverse capacity
request fails after the resumed writer adds a third buffer. A read allows
a later restoration, but it consumes old data and leaves the new tail and
completed write intact. Eight cases recover the original queue counters
while retaining a different history.

## Execution evidence

This analysis and adjacent [measurements.csv](measurements.csv) cover all
three raw directories created:

- `results/px1-pipe-growth-restore-20261010a/`: native module build rejected
  a 2,280-byte frame against its 2,048-byte limit; no guest ran.
- `results/px1-pipe-growth-restore-20261010b/`: native build passed, guest
  reached the runner's 120-second deadline without emitting any case record;
  its observer kept a writer file reference through the EOF drain.
- `results/px1-pipe-growth-restore-20261010c/`: corrected build and guest
  passed all 36 cases, module/client results and zero exit.

The CSV has one host-build failure, one guest timeout, 36 corrected cases,
client result, module result and derived totals: 41 records, 45,089 bytes,
below 1 MB. Each corrected case retains all 311 emitted integer fields and
six derived fields. The complete union has 345 columns. Neither earlier
attempt supplies a measured case verdict; emitted case counts are zero.

| Compressed raw | Build failure bytes | Timeout bytes | Passing run bytes |
| --- | ---: | ---: | ---: |
| `build.log.gz` | 293 | 60 | 60 |
| `build-failure.json.gz` | 247 | — | — |
| `commands.json.gz` | — | 413 | 410 |
| `compiler-qemu.txt.gz` | 428 | 428 | 428 |
| `console.log.gz` | — | 8,973 | 19,700 |
| `summary.txt.gz` | — | — | 10,127 |
| `first-frame-Makefile.gz` | 37 | — | — |
| `first-frame-probe.c.gz` | 3,141 | — | — |
| `first-pinned-client.cpp.gz` | — | 2,816 | — |
| `first-pinned-probe.c.gz` | — | 3,166 | — |
| `runner-timeout.log.gz` | — | 196 | — |
| Total | 4,146 | 16,052 | 30,725 |

All seventeen compressed raw files are retained, totaling 50,923 bytes.
Uncompressed command/summary duplicates are removed only after this analysis
and CSV are pushed and equality with their gzip versions is checked.

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) builds a native
module with configured Kbuild and a static C++17 client, then directly boots
the existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` with
QEMU `-enable-kvm -cpu host -smp 4 -m 512`. The temporary small initramfs
contains BusyBox, module and client. Canonical IR, BTF and images are not
copied. No whole-image batch or BPF verification runs.

Host identities are GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld
2.42 and QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18). Both executed guests
identify `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build #63, SMP
PREEMPT_DYNAMIC, Sat Oct 3 23:25:12 UTC 2026. The dirty suffix is retained.
Module taint appears at guest times 1.104721 and 2.243664.

The timed-out guest switches to kvm-clock at 0.618911, switches its default
tracing clock to global at 0.884812, reports a CPU 2 watchdog read timeout at
11.919738, and marks TSC unstable at 13.919579–13.920426. The passing guest
switches to kvm-clock at 0.948755, switches its tracing clock to global at
1.486580, and reports TSC instability at 2.119107–2.120010 before the module
loads. Neither reports a later active clock source change. These notices
remain in compressed raw. User intervals use `CLOCK_MONOTONIC`; native
worker/grace timestamps use `ktime_get_ns`, not raw TSC or tracing time.
Neither console contains WARNING, Oops or kernel BUG. Positive, ordered
timestamps establish no clock-accuracy or latency guarantee.

## Two diagnostic failures and repairs

The first Kbuild reports `-Werror=frame-larger-than=`: `control_ioctl` has a
2,280-byte frame, larger than 2,048. Its local input record includes seven
snapshots. The repair makes that private input record static, under the
already held `control_lock`. The frame threshold and all compiler warnings
remain unchanged. The original module/Makefile and actual build command,
return code and diagnostic are retained. This is a native probe build
failure, not a BPF rejection or guest result.

The second guest emits no PX1 records and the runner raises
`RuntimeError: KVM probe timed out`. The full console records QEMU termination
on signal 15; the actual host exception is compressed separately. Source
diagnosis: `BEGIN` keeps `fget` references to the reader and writer. The client
closes its writer descriptor, then drains until EOF before calling `FINISH`.
The old observer releases the writer reference only in `FINISH`, so a final
file release cannot occur during that drain. This source ownership cycle
explains the timeout; the failed console does not measure the precise blocked
stage or any resize/snapshot values, so none is recovered as a case result.

The corrected observer joins the worker in `GROWN`, then releases its private
writer reference immediately. The client writer descriptor still remains
open until the final drain. The observer keeps only the reader reference
needed for snapshots, which does not hold the pipe's write end open.
The private completion is persistent (`complete_all`), and the real thread
return is joined through `kthread_stop_put`. No native pipe or wait fields
are edited. The original timeout client is identical to the passing one;
the module repairs are the storage change and the earlier writer release.

The passing run needs no serial reconstruction. The extractor requires all
311 unique fields, all 36 expected cases, exact history/verdict totals and
ordered timestamp arithmetic. It does not discard unknown interruptions or
invent missing data from the two failed attempts.

## Setup and measured state

Three modes cover a no-worker control, a worker sleeping before any progress,
and a worker sleeping after producing two full pages. The pipe starts at
two slots (8,192 bytes). Control and zero-progress modes prefill two `#`
pages from the client; the partial-progress worker produces two `Q` pages.
The worker's tail is one, seven or 4,096 bytes, with a repeated alphabet
payload. Its real `kernel_write` waits on the pipe's write wait queue.
The initial active-worker snapshots show one matching waiter,
`TASK_INTERRUPTIBLE`, off CPU. Controls have no worker or write invocation.

The client grows the ring to four slots (16,384 bytes). The observer joins
the original worker before the grown snapshot, and no reader has drained
anything. Active modes now have three queued buffers: both original pages
and a new tail page, all with native anonymous flags 16, reference count one
and the original operations table. Controls still have two buffers.

After a 3/20 ms hold, every case requests the original 8,192-byte capacity.
The observer captures the result, waits through actual `synchronize_rcu`,
and captures again. The client reads one original full page, requests 8,192
again, observes the retained queue, closes the writer, and drains through EOF.
Three modes × three tail lengths × two holds × two repetitions give 36 cases.
Tail-length labels in controls supply paired inputs; no control tail is written.

| Corrected observation | No-worker controls | Zero-progress workers | Partial-progress workers |
| --- | ---: | ---: | ---: |
| Cases | 12 | 12 | 12 |
| Buffers after growth | 2 | 3 | 3 |
| First restore succeeds | 12 | 0 | 0 |
| First restore returns `EBUSY` | 0 | 12 | 12 |
| Native worker entries / returns | 0 / 0 | 12 / 12 | 12 / 12 |
| Retry restores original capacity after read | 12 | 12 | 12 |
| New tail remains after retry | 0 | 12 | 12 |
| Original scalar queue counts match after retry | 0 | 4 | 4 |

Initial capacity, maximum usage, `nr_accounted` and observed per-user
`pipe_bufs` are two. Growth changes them to four. Failed restoration preserves
four, the same array pointer, all three page/range/method identities and
head/tail 3/0; controls successfully replace the array and account two.
Grace changes no queued bytes, pages, methods, cache slots or occupancy.

After the first read, original page ID 1 is cached with one reference.
The queue retains original page ID 2, followed by the new tail in active modes.
Retry replaces the array and resets head/tail to 2/0 for active modes or
1/0 for controls, with capacity/accounting two. Cached page ID 1 survives.
After the final drain, both original pages are cached with one reference;
there are no queued buffers. The observer takes no page references and
compares saved addresses only as integers while queue/cache ownership keeps
them live. It never dereferences saved addresses or asserts identity after
final close. Original operations remain resident; no retirement is attempted.

All 24 worker calls return their full requested one/seven/4,096 bytes or
8,193/8,199/12,288 bytes, exactly once. All 12 partial-progress histories
contain the earlier two-page prefix exactly once. The first reads return
147,456 original bytes in total; complete histories return 327,744 matching
bytes through 36 EOFs, with zero errors. These worker counters exclude client
prefill writes. In eight full-tail cases, retry recovers capacity, usage,
accounting, head/tail, slots and byte count equal to the initial snapshot.
The queue nevertheless contains the second old page and the new tail;
the first old page has already been returned to the reader. Equal counters
therefore do not establish an inverse of the history.

## Timings and what it teaches

Values are observed minimum / median / maximum ns across 12 cases per mode.
Initial setup is excluded. Growth-to-return starts before `F_SETPIPE_SZ` and
ends when the original worker call returns; no such interval exists in controls.

| Interval | Controls | Zero-progress | Partial-progress |
| --- | ---: | ---: | ---: |
| Growth syscall | 1,140 / 1,710 / 2,260 | 16,990 / 18,880 / 23,730 | 15,330 / 20,020 / 26,340 |
| First restore | 1,420 / 2,465 / 8,550 | 1,150 / 4,900 / 7,840 | 1,150 / 4,490 / 7,320 |
| Retry after read | 1,830 / 4,715 / 5,740 | 1,460 / 4,865 / 5,810 | 1,050 / 3,670 / 7,130 |
| Native RCU grace | 7,180,880 / 28,320,935 / 47,616,740 | 26,612,510 / 36,922,245 / 48,452,300 | 4,421,300 / 29,747,325 / 53,722,030 |
| Growth to worker return | No worker | 33,620 / 45,145 / 69,960 | 39,390 / 56,075 / 169,050 |
| Final drain | 3,040 / 3,625 / 6,080 | 4,630 / 5,995 / 22,350 | 4,000 / 5,385 / 9,750 |

The holds, scheduler and clock notices are interpretation limits. These costs
are native operation observations, not compiled migration/rollback overhead,
causal performance advantages or universal bounds.

[`pipe_resize_ring`](../../../../../kernel/fs/pipe.c) rejects a target smaller than
occupied buffer slots; successful resize wakes writers. This lets growth
release an entered operation whose output then makes the reverse resize
illegal. A grace period does not erase those independently owned buffers.
Inference for [design rollback](../../../../../docs/design.md#safety): an inverse
must cover the progress a publication permits, not merely restore one capacity
field. After a read, capacity restoration preserves the current history;
it cannot retract the completed write or the data already consumed.

This native control performs no BTF layout migration, partial-copy abort,
compiled switching, verified restart reconstruction, arbitrary competing
writer arbitration, code retirement or stock admission. It does not implement
or invalidate the design's admission protocol. The next question is how one
growth affects several already sleeping writers and their remaining wait entries.
