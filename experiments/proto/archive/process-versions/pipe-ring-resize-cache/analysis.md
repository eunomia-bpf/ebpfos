# Replacing an empty pipe ring does not replace its page-cache ownership

The 48-case native KVM experiment answers the next question from
[the empty-page cache prototype](../pipe-empty-page-cache/README.md).
All 60 real pipe resize calls replace the buffer array, including same-size
requests, while leaving the pipe's cached pages intact. Twelve cases retain
two cached pages with a one-slot ring. All later rewrites reuse the first
cached page, and every read history matches.

## Execution evidence

This analysis and the adjacent [measurements.csv](measurements.csv) cover
the only raw directory created:
`results/px1-pipe-ring-resize-cache-20261010a/`.
The first native module/client build, first guest execution and first
extraction passed. There are no failed build or guest attempts. The CSV
contains 48 cases with all 201 emitted integer fields and two derived fields,
client result, module result, derived totals, five console-reassembly records
and the initial host publication failure:
57 records, 36,012 bytes, below 1 MB.

| Retained file | Compressed bytes | Content |
| --- | ---: | --- |
| `build.log.gz` | 60 | Actual Kbuild module and static C++ client builds |
| `commands.json.gz` | 415 | Build, archive and KVM commands |
| `compiler-qemu.txt.gz` | 428 | Compiler, linker and QEMU versions |
| `console.log.gz` | 16,699 | Complete guest console |
| `summary.txt.gz` | 7,040 | Runner's extracted PX1 output |
| `first-whitespace.csv.gz` | 5,276 | Original CSV rejected by Git whitespace checking |
| `first-whitespace-extract.py.gz` | 2,879 | Original extractor before the representation repair |
| `publication-whitespace.log.gz` | 198 | Reproduced original Git diagnostic, exit 2 |
| Total | 32,995 | All eight gzip files retained |

Uncompressed command/summary duplicates are removed only after this analysis
and CSV are pushed and equality with their gzip versions is checked. No
compressed raw result is removed.

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) uses the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` directly with QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. The temporary small initramfs contains
BusyBox, the native observer and static client. Canonical IR, BTF and images
are not copied; no whole-image batch runs. Actual tool identities are
GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42, and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18).

The guest banner is `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
SMP PREEMPT_DYNAMIC, Sat Oct 3 23:25:12 UTC 2026. Its dirty suffix is retained;
this is native execution, not stock BPF admission. Out-of-tree module taint
appears at guest time 1.783983.

The console reports switching to kvm-clock at 1.014643, with no later clock
source change. It also reports a CPU 3 clocksource-watchdog read timeout at
3.079741 and TSC instability due to inter-CPU skew at 4.079590–4.080507.
These notices remain in raw and CSV. Timings use kernel `ktime_get_ns` and
user `CLOCK_MONOTONIC`, not a raw TSC counter. All measured intervals are
positive, arithmetic is exact and each case's timestamps are ordered. The
notices and host scheduling remain limitations on interpreting these costs;
ordered timestamps do not prove timing accuracy or a latency bound. No
WARNING, Oops or kernel BUG is present.

Five intact notice fragments interrupt three client rows:

| Case | Split point | Retained notice |
| ---: | --- | --- |
| 1 | `res` + `ize2_max_usage=2` | Mouse registration, 1.949550, `/devices/platform/i8042/serio1/input/input2` |
| 1 | `resize2_` + `head=0` | Keyboard registration, 1.953975, `/devices/platform/i8042/serio0/input/input3` |
| 12 | `grace_begi` + `n_ns=2520310630` | Watchdog remote CPU 3 read timed out, 3.079741 |
| 23 | `seed` + `_cache1_refs=0` | Marking clocksource tsc unstable due to inter-CPU skew, 4.079590 |
| 23 | `empty_ring_size=2` + following field separator | CPU1 15880814522 < CPU0 15880815094 cycles, and marking TSC unstable due to watchdog, both 4.080507 |

The extractor rejoins only these exact observed boundaries and notices.
Each removed fragment has its own CSV record as a reversible JSON string,
including its original CRLF endings, with the final two-line block retained
together. Compressed console bytes are unchanged. Unrecognized
interruptions are not stripped, and missing values are not invented.

## Publication failure and representation repair

The first numeric extraction passed, but the staged Git whitespace check
returned 2 for one physical CSV line. Its two-line notice field contained an
original CRLF inside a properly quoted CSV value. The writer already used
LF record terminators; this was an embedded carriage return, not a default
CSV-record terminator. The original CSV, extractor and reproduced Git error
are retained in the three additional gzip files above.

The repaired extractor stores only notice fields as JSON strings, so their
CRLF and quoting survive a reversible representation without literal line
endings inside the CSV field. All preceding parsed non-notice fields remain
identical, and JSON decoding plus the original trim matches the preceding
notice values. The new representation also retains the final CRLF that the
old notice writer trimmed. Every full decoded fragment occurs verbatim in
the unchanged raw console. The CSV records the original host check failure;
the staging check is rerun against this representation. No native code or
execution result changed and no guest rerun was needed. This extends the
[existing CSV publication lesson](../../../../../archive/lessons/csv-writer-git-whitespace.md)
rather than adding another formatting rule.

## Setup and recorded state

Each case creates one ordinary, non-packet pipe and sets its capacity to
8192 bytes, two guest pages. A real write fills one or two full 4096-byte
anonymous pages with `#`, and a real exact read consumes every byte while
the writer remains open. The observer records those original queued pages
before consumption, then the cached pages afterward.

The four resize paths are same-size 8192, shrink to 4096, grow to 16384,
and shrink to 4096 followed by growth to 16384. There are two warm-page
counts, four paths, rewrite lengths 1/7/4096 and two repetitions: 48 cases,
12 per path and 24 per warm-page count. Paths 0–2 make one measured resize
call; path 3 makes two, totaling 60. The initial capacity setup is excluded
from that count.

Seven observing ioctls per case capture seed, empty, first resize, second
resize, native grace, rewrite and final drain: 336 calls. For paths without
a second resize, that stage is a further snapshot without mutation. All
48 grace ioctls execute actual `synchronize_rcu` outside the pipe/control
mutexes. Kernel clocks bracket that operation; separate user clocks bracket
the whole ioctl. A new ordinary write supplies `N` repeated 1, 7 or 4096
times, fits every final capacity, and is followed by writer close and an
exact history check through EOF.

Each snapshot records ring size, maximum usage, the pipe's `nr_accounted`
field, head/tail indices, queue length and bytes, whether the ring address
changed since the previous observation, and the number of non-NULL buffer
operations pointers in the entire current ring. It also records both queued
buffers' offsets, lengths, flags, reference counts and original-page IDs,
and both cache slots' original-page IDs and reference counts.

The native observer takes a temporary reader-file reference and the real
pipe mutex, with no page reference, ring/cache edits or method substitution.
Original page IDs are integer address comparisons, never dereferenced saved
pointers. Both pages remain held by their queue, cache or native writer reuse
operation throughout the comparisons; no freed-page address is used to
establish reuse. Ring change compares against the immediately preceding
live ring observation. The native resize allocates the replacement before
freeing that current ring, so equality is not interpreted against a much
older freed array that a later allocation could reuse. Starting each fresh
case resets those comparisons. No comparison is made after final reader
closure.

## Results

| Path | Cases | Resize calls / actual ring replacements | First ring slots | Final ring slots | Two cached pages with first ring one slot |
| --- | ---: | ---: | ---: | ---: | ---: |
| Same 8192 | 12 | 12 / 12 | 2 | 2 | 0 |
| Shrink 4096 | 12 | 12 / 12 | 1 | 1 | 6 |
| Grow 16384 | 12 | 12 / 12 | 4 | 4 | 0 |
| Shrink then grow | 12 | 24 / 24 | 1 | 4 | 6 |

Before resize the empty ring has head equal to tail, at one or two depending
on the warm write. All first resizes replace its array and set both indices
to zero, including the 12 same-size calls. All second growth calls replace
it again; the 36 observation-only second stages show no ring change. Ring
size, maximum usage and `nr_accounted` equal the selected slot capacity in
every stage.

All 24 one-page and 24 two-page cache sets preserve their original identities,
slot order and one-reference counts through each resize and all 48 RCU grace
periods. In the 12 two-page first-shrink cases, the ring size, maximum usage
and `nr_accounted` are each one while the independent cache retains two
pages. This is the source's separate ring-capacity and cache-storage state,
not evidence of an accounting defect or a census of global user charges.

Every rewrite consumes cache slot zero and queues the same original first
page with offset zero, its new length, flag 16 (`CAN_MERGE`) and one reference.
For two-page warms, the second original page remains in cache slot one with
one reference. The new queued buffer is the only non-NULL operations pointer
in the current ring. Before rewrite and after final consumption, every
current ring slot has NULL operations while caches still hold the pages.
This observes current ring targets only; it is no proof that a component
has no other stored callback targets.

Final queues are empty, head and tail are one, and the original cache set is
restored. The reader stays open through that observation. Warm histories
return 294,912 bytes and new histories 65,664, for 360,576 checked bytes,
48 EOFs and zero errors. Final cached ownership is measured before reader
closure, without a physical-freeing claim.

## Measured costs and limits

The table reports min / median / max in nanoseconds for 12 cases per path.
Resize and rewrite intervals are native syscall costs. Grace intervals
bracket `synchronize_rcu` itself; the experiment does not globally pause
Linux. All costs and outliers remain in the CSV.

| Path | First resize ns | Second resize ns | Native grace ns | Rewrite ns |
| --- | --- | --- | --- | --- |
| Same size | 620 / 885 / 1270 | Not called | 13584020 / 98260065 / 107727580 | 6320 / 8130 / 33440 |
| Shrink | 600 / 805 / 2070 | Not called | 92784460 / 95853570 / 99934400 | 2460 / 8130 / 10580 |
| Grow | 610 / 765 / 1010 | Not called | 95766739 / 99718990 / 103778610 | 3640 / 7675 / 9130 |
| Shrink then grow | 840 / 1455 / 1800 | 440 / 580 / 890 | 91784490 / 95840180 / 107735700 | 3010 / 7430 / 9230 |

The 60 resize calls span 440–2070 ns. Native grace spans 13.58402–107.7357 ms,
and final drains 1690–9260 ns. The 33440 ns rewrite maximum is retained.
Cases run in loop order with two repetitions and no randomization. The
clock notices above, scheduling and allocator state limit comparison;
these native observations do not establish compiled component costs,
causal speed differences or guarantees.

## What it teaches

The [native ring resize](../../../../../kernel/fs/pipe.c) replaces `pipe->bufs`
and adjusts ring/index/capacity fields while leaving `pipe->tmp_page` alone.
The [pipe type](../../../../../kernel/include/linux/pipe_fs_i.h) holds both as
separate reachable fields. Empty child-array replacement can therefore
coexist with unchanged owned storage outside that array, even when the
cache contains more pages than the new ring has slots.

Inference for component migration: preserve ownership reachable from the
parent as well as state represented by the child being replaced. Traversing
only current queued buffers or treating the capacity count as the number
of live owned pages would omit the cache state measured here. This extends
[the empty-cache ownership lesson](../../../../../archive/lessons/px1-empty-pipe-page-cache.md)
with actual child-array replacement and a capacity/cache mismatch, and is
recorded in [the new lesson](../../../../../archive/lessons/px1-pipe-ring-resize-preserves-cache.md).

This is sequential native resizing, not a change of BTF type layout,
BTF-generated migration, eBPF compilation, verifier admission or old-code
retirement. No occupied resize, failed shrink, concurrent users, file-backed
pages or third-page cache eviction is tested. The existing
[design](../../../../../docs/design.md) owns runtime migration and source equivalence.

Next question: does a rejected shrink of an occupied, wrapped ring preserve
queued bytes, stored methods and separately cached pages?
