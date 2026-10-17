# A grandchild's future methods outlive two drained and closed queues

Execution: `results/px1-tee-descendant-retirement-20261010a/`. The adjacent
[measurements.csv](measurements.csv) contains all 72 cases, client/module
results and derived totals: **75 records, 94,579 bytes**. The first build,
first KVM execution and first extraction passed. No guest rerun was needed.

## What ran

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) built
[probe.c](probe.c) against `.build/kvm-test-kernel-x86_64` with Kbuild `-j2`,
compiled [client.cpp](client.cpp) as a static C++17 program, and booted the
existing `arch/x86/boot/bzImage` directly with QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. No kernel source or image was changed,
and no canonical IR, BTF or image was copied. All new code is confined to
this prototype; no product compiler, verifier, JIT or runtime was executed.

The native guest reports `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build `#63
SMP PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. GCC/G++ are `13.3.0`
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`); GNU ld is `2.42`; QEMU is `8.2.2`
(Debian `1:8.2.2+ds-0ubuntu1.18`). The compiler output is retained compressed.

The console selects `kvm-clock` at 4.322094 s, records a CPU 1 clocksource
watchdog timeout at 4.575144 s, and reports the native module taint at
6.824610 s. No later clocksource switch, TSC instability, `WARNING:`, `Oops:`
or `kernel BUG` appears. All timing outliers remain in the CSV, including
long grace waits and a 4.53784 ms predecessor drain. The run does not identify
the cause of scheduling or timing variation, and its samples are not bounds.

## Setup

Each case creates a fresh memfd containing 4096 `#` bytes and three ordinary
pipes of 8192-byte capacity. Queue 0 receives a 1, 7 or 4096-byte seed by
normal write or actual file-to-pipe splice. File-backed seeds use offsets
17, 123 or 0; anonymous seeds use offset 0.

As in the [preceding two-queue control](../tee-operations-rebind/README.md),
two immutable, resident diagnostic operations tables have distinct entry
functions. Each `get`, `confirm`, `release` or `try_steal` entry increments
its old/new counter and delegates to the original Linux table saved for
this case. Confirm/release record entry timestamps before delegation.
Anonymous Linux buffers lack a native confirm method; the diagnostic
confirm wrapper returns zero in that case. Its entry still demonstrates
which stored table the actual read selected. No steal operation occurs.

The module installs its old table on queue 0. The client calls real
`tee(queue0_reader, queue1_writer, size, 0)`, then duplicates the child with
`tee(queue1_reader, queue2_writer, size, 0)`. These are native Linux calls,
not a simulated buffer copy or a replacement pipe implementation.

| Method | Rebinding order | Queue 0 | Queue 1 | Queue 2 |
|---|---|---|---|---|
| 0 | edit 0/1 after both duplications | new | new | old |
| 1 | edit all three after both duplications | new | new | new |
| 2 | edit 0/1 before duplicating 1 into 2 | new | new | new |

Each method has 24 cases. Table edits assign only each selected buffer's
`ops` field under its pipe mutex. No other task touches these fresh queues
during edits, and no pipe operation observes the intermediate state between
separate edits. The control does not implement atomic concurrent publication.

The client writes `@` to the selected memfd byte and verifies all 4096 source
bytes. It closes the memfd, snapshots all three buffers, closes the known
queues' writers, and drains queues 0/1 in either order. Each drain reads one
byte, reads the entire remainder and reaches actual EOF, checking the full
returned string. A snapshot confirms both known queues are empty; their
readers are then closed and their descriptor entries set to -1. Subsequent
observations obtain only queue 2's reader file. No module file or page
reference retains either predecessor across calls.

Only after those closures does a separate ioctl complete actual native
`synchronize_rcu()`, outside the pipe locks. The client holds 3 ms, then closes
the remaining writer and fully reads queue 2 to EOF. Its complete history
must match the seed, including any file-backed mutation. The case can end
only after all observed queues are empty.

Ten snapshots record installation, first duplication, second duplication,
completed edits, source-file closure, known-queue drains, known-queue
closures, completed grace, completed hold, and final consumption. There are
**720 recorded snapshots and 168 bind ioctls: 888 successful control calls**.
Two seed kinds, three methods, three sizes, two predecessor drain orders and
two repetitions give **72 cases**. The snapshot ABI includes presence flags
so empty live predecessor queues are distinct from queues whose descriptors
have been closed. The diagnostic locks present queues in a fixed 0/1/2 order
and takes no page reference. There are no concurrent reversed pipe pairs.

## Measured ownership and calls

Anonymous page counts rise **1 → 2 → 3** across the two `tee` calls;
file-backed counts rise **3 → 4 → 5**. The extractor uses each observed
baseline and verifies each duplication increment. Closing the memfd leaves
three references in every case and removes the file-cache mapping. Draining
the two known queues leaves queue 2 with reference count 1. Closing their
descriptors, completing grace and holding do not change that surviving
reference or its chosen operations table.

The original anonymous buffer retains flags 16 (`CAN_MERGE`); file-backed
buffers begin with flags 0. Both duplicates have flags 0. All retained
offsets and lengths match the source seed until consumption. Only the
selected operations fields change during rebinding.

| Method | Cases | Get entries old/new before grace | Predecessor releases old/new before grace | Grandchild confirm entries old/new after grace | Grandchild releases old/new after grace |
|---|---:|---|---|---|---|
| edit two predecessors | 24 | 48 / 0 | 0 / 48 | 40 / 0 | 24 / 0 |
| edit all three | 24 | 48 / 0 | 0 / 48 | 0 / 40 | 0 / 24 |
| edit predecessors before second copy | 24 | 24 / 24 | 0 / 48 | 0 / 40 | 0 / 24 |

Across all methods, there are **120 old and 24 new get entries**,
**40 old and 320 new confirm entries**, and **24 old and 192 new release
entries**. Before the grace period, each case has exactly two completed
new releases and no old confirm or release entry. One-byte buffers need
one confirm; larger buffers need two, for the one-byte read and remainder
read. Each consumed buffer is released once. All counters and callback
timestamps agree with the actual table in each accessed queue.

All 24 method-0 grandchildren enter old confirm/release only after the native
grace period and held snapshot. Old release entry occurs
**3.10538–4.89013 ms after grace completion**. No old callback was still
running when the grace wait began: the only earlier old entries were
synchronous `get` calls during duplication. These later entries are future
calls through a descendant buffer that the two-object edit did not cover.

Rows 36 and 38 show file-backed one-byte seeds, with opposite predecessor
drain orders. Both known queues have absent descriptor flags at the final
snapshots, while queue 2 retains table version 1 and reference count 1.
Row 36's grace lasts 39.73923 ms and its old release enters 3.12349 ms after
that wait. Row 38's grace lasts 44.65271 ms and old release enters 3.16111 ms
later. Row 48 explicitly rebinds queue 2, leaving version 2 and only new
final calls. Row 60 creates queue 2 from already-rebound queue 1; the second
get and its later read/release are new calls without any grandchild edit.

All **108 file-backed pipe histories** observe first byte `@`; all
**108 anonymous pipe histories** retain `#`. Every following byte is `#`.
All 216 complete strings match and reach EOF: **295,488 bytes returned**,
zero source/history errors, and all final queues empty or already closed.
No packet mode, operation restart, tail write or capacity wait is used.
Eventual physical-page freeing is not observed.

## Timings

| Method | Cases | Bind ioctl total, ns | Bracketed stores total, ns | First `tee`, ns | Second `tee`, ns | Native grace, ns |
|---|---:|---|---|---|---|---|
| edit two predecessors | 24 | 1480–2750 | 60–90 | 1520–65700 | 340–490 | 3397500–211693310 |
| edit all three | 24 | 2400–3490 | 90–110 | 1710–4140 | 340–380 | 13237330–142774570 |
| edit before second copy | 24 | 1520–2000 | 60–80 | 1420–3240 | 330–430 | 11501100–51770450 |

Bind totals add the two or three separate ioctls, including file lookup,
locking and observations. Store totals add kernel timestamps bracketing
each pointer assignment after acquiring locks. These are diagnostic edit
intervals, not a complete switching pause. Each `tee` interval brackets that
syscall alone and includes wrapper counting and native page reference
acquisition. Source preparation, mutation/verification, snapshots and serial
printing are outside these intervals.

| Method | Predecessor drain, ns | Predecessor reader closes, ns | Observed 3 ms hold, ns | Final descendant drain, ns |
|---|---|---|---|---|
| edit two predecessors | 2290–7650 | 1900–4100 | 3098550–4859300 | 3200–64600 |
| edit all three | 2430–7900 | 2010–43010 | 3098640–6232670 | 2780–128570 |
| edit before second copy | 2250–4537840 | 2020–6330 | 3102090–6876450 | 3910–37630 |

Drain intervals include reads, EOF and string checking. Close intervals
bracket both predecessor reader closes. Grace timestamps bracket native
`synchronize_rcu` before any pipe lock; observed hold is between the grace
and held snapshots. Outliers remain intact. There is no ordinary-call
overhead or throughput comparison, and these instrumented native timings
cannot establish compiled component publication or retirement costs.

## What it teaches and limits

[Linux's `link_pipe`](../../../../../kernel/fs/splice.c) obtains another reference
and copies the source buffer, including its current operations pointer.
It can be called on a previously duplicated buffer just as on the original.
[Pipe reads](../../../../../kernel/fs/pipe.c) use the accessed buffer's methods;
the [helpers](../../../../../kernel/include/linux/pipe_fs_i.h) load that buffer's
table for confirmation and release. A later descendant therefore carries
its own independent future call target.

The new observation beyond the preceding control is that both initially
known queues can be rebound, fully consumed and closed before waiting,
while a copy of their copy remains live and enters old methods later. A
list limited to original and first-generation effects is insufficient for
retirement. The runtime's effect ownership and rebinding must follow further
duplication of objects carrying methods. Creating the descendant after its
parent is rebound inherits the new target in this sequential setup, but is
not a protocol for closing concurrent creation races.

All diagnostic tables, wrapper code and delegated native code remain
resident. The control descriptor pins the module while its tables are in
use; queue 2 is drained and closed before that descriptor closes and the
runner removes the module. There is no call through freed code, no compiled
eBPF switch, BTF migration, concurrent publication or general reclamation
proof. The switching obligations remain in
[the design](../../../../../docs/design.md); this prototype adds no product path.

## Evidence retention

The cited run retains `build.log.gz`, `console.log.gz`, `commands.json.gz`,
`summary.txt.gz` and `compiler-qemu.txt.gz`: **five files, 55,323 bytes**.
Commands and summary were compressed losslessly. Only their uncompressed
duplicates are removed after this analysis and CSV are pushed; all compressed
evidence remains.

The console contains 72 intact rows with all **396 raw fields** per case.
No notice splits a row, no missing value is supplied, and no reassembly or
normalization of the raw console is needed. [The extractor](extract.py)
checks the full matrix, queued metadata, exact old/new counts, timing order,
source/history checks and final outcomes, and adds four derived data fields.
Fresh extraction is compared byte for byte before publication. No whole-image
batch ran.
