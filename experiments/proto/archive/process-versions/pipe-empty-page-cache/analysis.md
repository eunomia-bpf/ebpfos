# An empty pipe can own the final page reference for later reuse

The 72-case native KVM experiment answers the next question from
[the moved-page append prototype](../splice-moved-page-append/README.md).
An anonymous pipe-buffer release does not cache a page while a second
queued holder remains. The final consumer, with an available cache slot,
retains the page in that pipe's cache. All 54 cases with both queues empty
keep the original page cached across a native RCU grace period. Later writes
reuse it only in that owning pipe. All read histories match.

## Evidence and execution

This analysis and the adjacent [measurements.csv](measurements.csv) cover
the only raw directory created:
`results/px1-pipe-empty-page-cache-20261010a/`.
Its first build, first KVM execution and first extraction passed. The CSV
has 72 cases plus client result, module result and derived totals: 75 records,
63,719 bytes, below 1 MB. Each case retains all 266 emitted integer fields
and three derived ownership fields. The extractor checks the full Cartesian
set, all nine pairs of queue/cache observations, result lines, timing
arithmetic and recorded byte totals.

| Retained raw file | Compressed bytes | Content |
| --- | ---: | --- |
| `build.log.gz` | 60 | Actual native module and static client builds |
| `commands.json.gz` | 411 | Build, archive and QEMU commands |
| `compiler-qemu.txt.gz` | 428 | Compiler, linker and QEMU versions |
| `console.log.gz` | 24,429 | Complete guest console |
| `summary.txt.gz` | 14,337 | PX1 output extracted by the runner |
| Total | 39,665 | All five gzip files retained |

The uncompressed command/summary duplicates are removed only after this
analysis and CSV are pushed and equality with their gzip versions is checked.
No raw result is removed. There are no failed attempts or console row
reassemblies in this run. Every long client row is intact; the extractor
does not remove kernel notices or supply missing fields.

The unchanged [small KVM runner](../../runtime/rcu-function-switch/run.py) builds the
native observer through the configured kernel's actual Kbuild and the C++
client with GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1). GNU ld is 2.42;
QEMU is 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18). The command uses
`-enable-kvm -cpu host -smp 4 -m 512` and reads the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` directly. Only the small
BusyBox/module/client initramfs is assembled temporarily. Canonical IR, BTF
and images are not copied, and no whole-image batch runs.

The actual guest is `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
SMP PREEMPT_DYNAMIC, Sat Oct 3 23:25:12 UTC 2026. Its dirty suffix is retained.
This is native execution, not stock BPF admission. The guest switches to
kvm-clock at 2.153473. A CPU 1 watchdog read timeout appears at 2.349875,
out-of-tree module taint at 3.641409, and mouse registration at 3.698554.
None interrupts a case row. No WARNING, Oops, kernel BUG, TSC-unstable notice
or later clock-source change is present. Every recorded interval is positive
and each case's user/kernel timestamps are ordered; this establishes no
latency bound.

## Setup

Each case starts with two ordinary, non-packet pipes of 8192-byte capacity,
a 4096-byte guest page size, and empty caches. A real ordinary write seeds
the original with `#` repeated 1, 7 or 4096 times. Orders 1–3 use real `tee`
to duplicate the complete seed into the second pipe, sharing its page while
retaining independent buffer metadata. Order 0 leaves that pipe unseeded.

| Order | Consumption before grace | Ownership at grace | Original rewrite | Alias rewrite |
| ---: | --- | --- | --- | --- |
| 0 | Original, no alias seed | Original empty, original page cached there | Reuses original page | Allocates another page |
| 1 | Original; alias seed stays queued | Original empty with no cache; alias holds original page | Allocates another page | Consumes alias seed, then reuses its cached original page |
| 2 | Alias, then original | Both empty; original page cached in original pipe | Reuses original page | Allocates another page |
| 3 | Original, then alias | Both empty; original page cached in alias pipe | Allocates another page | Reuses cached original page |

A one-byte read from the first consumer precedes the first consumption
snapshot. For seven-byte and full-page seeds it leaves a source suffix;
for one-byte seeds it completes that buffer. The remaining seed is read
exactly, without waiting for EOF while the writer stays open. The additional
consumer reads required by orders 2 and 3 occur before grace. Order 1 instead
reads its held alias seed after the original's new write. Every seed read
must equal its expected `#` history, including that held-alias check.

After consumption the observer runs actual `synchronize_rcu` outside any
pipe or control mutex, then observes both queues and caches again. Kernel
`ktime_get_ns` timestamps bracket the grace operation itself; separate user
`CLOCK_MONOTONIC` timestamps bracket the ioctl and both snapshots. Original
and alias writes then produce `O` and `N` histories, each 1, 7 or 4096 bytes.
Both writers close, both readers drain to EOF, and all returned bytes must
match exactly. Read descriptors remain open through final observations so
the empty-pipe caches can be observed before destruction.

Nine stages capture both real pipes: seed, shared, prefix, drained, grace,
original rewritten, alias drained, both written and done. This is 1296
observing ioctls, including 72 start captures, 72 actual grace operations and
72 final completion captures. Queue fields expose slots, bytes, offset,
length, flags, page reference count, original-page equality and presence of
queued operations. Cache fields expose the count and the original-page
equality/reference count of both `tmp_page` slots. Only the first cache slot
is populated in this bounded setup.

The module takes a temporary reader-file reference and the actual pipe
mutex to observe live queue/cache fields. It takes no page references and
changes no fields or operations. The original page address is stored only
as an integer for equality comparisons, never dereferenced as a saved pointer.
The original page remains held by a queued buffer, a cache or the writer's
reuse operation throughout these comparisons. Thus a different allocation
cannot recycle its freed address during a claimed reuse observation. No
comparison after the final reader closes is used as object identity.

There are four orders, three seed lengths, three rewrite lengths and two
repetitions: 72 cases, 18 per order. All pipe users run sequentially; observers
and grace calls do not compete with another writer or reader.

## Results

Initially every seed is one anonymous page with one reference, flag 16
(`CAN_MERGE`) and no cached page. Tee adds one reference, leaves original
flag 16 and gives the alias flag 0. For all 48 prefix reads with a remaining
suffix, the first consumer retains a queued buffer at offset 1 and no cache.
For the 24 one-byte seeds, the first read removes the first buffer: order 0
caches its unique page, while orders 1–3 drop that pipe's shared reference
without caching it. The other seeded holder then has one reference.

| Order | Cases | Original cache at grace | Alias cache at grace | Queued alias at grace | Original reuses | Alias reuses |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 18 | 18 | 0 | 0 | 18 | 0 |
| 1 | 18 | 0 | 0 | 18 | 0 | 18 |
| 2 | 18 | 18 | 0 | 0 | 18 | 0 |
| 3 | 18 | 0 | 18 | 0 | 0 | 18 |

Before and after grace, all 54 original cached pages have one reference;
the other 18 original pages remain queued in the alias, also with one.
The caches and queued metadata stay unchanged across all 72 grace periods.
An empty queue therefore does not establish absence of owned page storage.

Original rewrites reuse the original page in all 36 order-0/order-2 cases
and consume that cache entry. Order-1/order-3 original rewrites get a different
page while the original remains live elsewhere, queued or cached. After the
alias seed is consumed, order-1/order-3 alias rewrites reuse the original
page from that pipe's cache in all 36 cases. Orders 0 and 2 use a different
alias rewrite page because the original page is now queued in the original.
Every rewrite uses one reference, offset zero, a fresh length and flag 16.
This includes the 36 reused alias pages whose earlier tee buffer had flag 0.

Examples 0, 18, 36 and 54 use one-byte seeds and one-byte rewrites, respectively
covering the four orders. Case 0's first read caches the original, grace keeps
it and the original rewrite reuses it. Case 18's original release leaves no
cache while its alias is live; the original rewrite is different, and later
alias consumption/rewrite reuses the original. Case 36 drains the alias
first, so the original caches/reuses the final reference. Case 54 drains the
original first, so the alias caches/reuses it even before the original rewrite.

After both new histories drain, all 144 pipes have empty queues and one
cached page. The original page is cached in the original for orders 0 and 2
and in the alias for orders 1 and 3. These final observations establish live
cache references before descriptor closure, not physical page freeing.

Original seeds return 98,496 bytes and alias seeds 73,872. The two new histories
return 98,496 bytes each, for 369,360 total. All histories match, with 144 EOFs
and zero errors. Discarding or overwriting a held alias would have failed the
order-1 seed comparison after the original rewrite.

## Measured costs

Every order has 18 cases. The table retains all measured values and reports
min / median / max. Write intervals are native syscalls, not compiled
component call costs. Grace intervals bracket `synchronize_rcu` itself;
the system is not globally paused by the experiment.

| Order | Native grace ms | Original rewrite ns | Alias rewrite ns |
| ---: | --- | --- | --- |
| 0 | 7.60131 / 98.56611 / 197.87664 | 4110 / 7365 / 93670 | 2160 / 5410 / 43210 |
| 1 | 54.45095 / 165.290555 / 302.55763 | 8090 / 10115 / 14720 | 580 / 875 / 2400 |
| 2 | 48.00537 / 105.330325 / 320.43943 | 5600 / 7075 / 9600 | 2930 / 5260 / 6900 |
| 3 | 3.53228 / 69.148735 / 185.56235 | 2480 / 10835 / 12530 | 530 / 1510 / 2970 |

Both new histories drain in 1520–79660 ns. The 93670 ns original write and
79660 ns drain outliers are retained. Orders run in loop order, with two
repetitions rather than randomized trials. Scheduling, allocation, page size
and cache state affect the measurements; neither the apparent write-cost
differences nor the grace durations establish a general performance bound.

## What it teaches

The [native anonymous release path](../../../../../kernel/fs/pipe.c) caches a page
only when its reference count is one and a cache slot is available. A later
allocation consumes that pipe's cached page. This differs from the previous
append experiment, where the merge flag allowed extending a live shared
page without requiring uniqueness. Reuse of released storage and append to
a live range have different source preconditions.

Inference for migration: traverse and retain `pipe_inode_info.tmp_page` as
owned live storage even when queue counts and lengths are zero. The final
consumer can move ownership from shared queued storage into one particular
pipe's cache, and a later write transfers it into a fresh buffer range and
flags. Queue traversal alone omits this reachable state. The cache fields
are page pointers, not stored buffer operations; retaining storage is a
separate obligation from tracing future callback targets. This is the
[new lesson](../../../../../archive/lessons/px1-empty-pipe-page-cache.md).

No cache migration, component switch, old-code unloading, eBPF compilation
or stock verifier admission occurs here. Only one page per pipe is cached;
full-cache eviction, multi-page writes, file-backed pages, concurrent users
and resource-pressure behavior are outside this experiment. The existing
[design](../../../../../docs/design.md) owns migration and source equivalence;
this native control adds measured state to those obligations.

Next question: does resizing an empty pipe's buffer ring preserve these
cached pages and their reuse behavior?
