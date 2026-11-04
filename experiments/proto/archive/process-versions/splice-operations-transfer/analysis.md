# A whole-buffer move changes its queue without reference callbacks

This analysis covers both `results/px1-splice-operations-transfer-20261010a/`
and `results/px1-splice-operations-transfer-20261010b/`. The adjacent
[measurements.csv](measurements.csv) contains **77 records, 79,418 bytes**:
72 guest cases, three results, one host build failure and one exact console
insertion. The first client build failed before KVM; the second build,
first KVM execution and first extraction passed. Both raw paths are retained.

## Native setup and identities

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) uses Kbuild `-j2`
to build [probe.c](probe.c) against `.build/kvm-test-kernel-x86_64` and GCC to
compile [client.cpp](client.cpp) as a static C++17 executable. The successful
run boots the existing `arch/x86/boot/bzImage` directly with QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. No kernel source or image changes, no
canonical IR/BTF/image copies, and no product compiler or runtime changes
were made. No BPF compiler, verifier or JIT ran.

The guest reports `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. GCC/G++ are `13.3.0`
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`); GNU ld is `2.42`; QEMU is `8.2.2`
(Debian `1:8.2.2+ds-0ubuntu1.18`). Compiler/version output is retained for
both attempts. The console selects `kvm-clock` at 2.389336 s, records a CPU 2
clocksource watchdog timeout at 2.554652 s, and reports native module taint
at 3.723816 s. A mouse discovery notice at 3.816069 s splits row 0. There is
no later clocksource switch, TSC instability, `WARNING:`, `Oops:` or
`kernel BUG`. Timing variation is retained without assigning an unmeasured
cause; these samples are not performance bounds.

## First build failure

Run `...20261010a/` built the native module, then G++ rejected client line 49:

```cpp
if (transfer!=0) bind(0); if (method==1) bind(1);
```

It reports one error under `-Werror=misleading-indentation`: the second
independent conditional appears misleadingly guarded by the first. The
compiler returns 1 and the runner raises `CalledProcessError`. No guest was
launched, so this is not a failed pipe experiment or verifier verdict.
The failed source is archived as `client-first-failure.cpp.gz` beside the
actual build log. Moving the second `if` to its own line preserves both
conditions and actions; warning flags and test behavior were unchanged.
The existing [build-warning lesson](../../../../../archive/lessons/kbuild-misleading-switch-break.md)
is extended with this recurrence. The CSV records the stage, flag, error
count, compiler return and absence of KVM execution separately from run b.

## What the guest did

Each case creates a fresh memfd containing 4096 `#` bytes and two ordinary
pipes with 8192-byte capacity. The source pipe receives 7, 17 or 4096 bytes
by normal write or actual file-to-pipe splice. File-backed seeds begin at
offset 123, 17 or 0, respectively; anonymous seeds use offset 0.

As in the [earlier table diagnostic](../tee-operations-rebind/README.md),
two immutable resident operations tables have separate old/new entry
functions. Get/confirm/release/steal wrappers count entries and delegate to
the original Linux methods saved for this case. Confirm/release record
entry timestamps before delegation. When the original anonymous table has
no confirm method, its wrapper returns zero. No steal operation occurs.
The module installs its old table in the source buffer and captures the
original page address as an integer observation, without taking a page
reference or retaining a reader file between ioctls. The saved address is
never dereferenced; snapshots access the actual queued buffer's page.

The real system call
`splice(source_reader, NULL, destination_writer, NULL, moved, 0)` transfers
the complete seed, one byte, or `floor(seed_size/2)` bytes. A snapshot records
both queues and all counters immediately afterwards. Method 0 edits only
the remaining source buffer, if one exists; a whole-buffer transfer leaves
no source buffer, so this method performs no table edit in those cases.
Method 1 edits the destination as well as any remaining source buffer.
All edits assign only the selected buffer's `ops` field under its mutex,
with no concurrent pipe users observing the sequential edits.

The client changes the source-file byte at the seed's initial offset to `@`
and verifies all 4096 file bytes, then closes the file. That byte belongs to
every transferred prefix; it is outside every remaining source suffix.
After closing the source writer, the client consumes the entire suffix,
verifies its full string and reaches actual EOF. Empty whole-transfer source
queues are also read to actual EOF. It snapshots the drained source, closes
its reader and records that descriptor as -1. Later ioctls obtain only the
destination reader; the observer keeps no source object reference.

Only then does an ioctl complete native `synchronize_rcu()` outside the pipe
locks. After a 3 ms hold, the client closes the destination writer and
consumes the transferred prefix to EOF, first reading one byte and then the
remainder. Every complete returned string must match. END requires both
observed queues to be empty.

Two seed kinds, three transfer sizes, two editing methods, three seed lengths
and two repetitions give **72 cases**. Nine snapshots per case give **648
recorded snapshots**; 84 bind ioctls bring the total to **732 successful
control calls**. Presence flags distinguish a live empty source queue from
one whose descriptors have closed. The diagnostic uses a fixed lock order
for the two fresh queues and has no concurrent reversed pipe pairs.

## Measured buffer transfer

| Transfer | Cases | Source after splice | Destination length | Additional page reference | Get/release entries during splice | Anonymous destination flags |
|---|---:|---|---|---:|---|---:|
| whole buffer | 24 | empty | full seed | 0 | 0 / 0 | 16 |
| one byte | 24 | suffix starting at offset+1 | 1 | 1 | 1 / 0 per case | 0 |
| half buffer | 24 | suffix starting at offset+moved | 3, 8 or 2048 | 1 | 1 / 0 per case | 0 |

Every destination retains the captured original page and old table at the
transfer snapshot. Whole moves preserve the source offset and flags, empty
the source, and leave the measured page reference count unchanged. Partial
transfers retain the original offset at the destination but advance the
source offset and shorten its length; they clear the destination merge flag.
Every remaining source buffer keeps its prior flags. Neither path enters
confirm, release or steal during the transfer.

Anonymous pages have baseline count 1; file-backed pages have count 3. The
extract uses the observed baseline and measures changes, rather than
treating the total as a count of pipe holders. Full moves leave destination
counts 1/3; partial transfers leave both queues observing 2/4. File closure
removes the mapping and leaves one reference for full moves or two for
splits. Source suffix consumption leaves destination count 1 in every case.
Source closure, grace and hold leave its page, metadata and binding intact.

| Transfer | Editing method | Cases | Future destination confirm entries old/new | Future destination release entries old/new |
|---|---|---:|---|---|
| whole | source only, no remaining buffer | 12 | 24 / 0 | 12 / 0 |
| whole | every live buffer | 12 | 0 / 24 | 0 / 12 |
| one byte | source only | 12 | 12 / 0 | 12 / 0 |
| one byte | every live buffer | 12 | 0 / 12 | 0 / 12 |
| half | source only | 12 | 24 / 0 | 12 / 0 |
| half | every live buffer | 12 | 0 / 24 | 0 / 12 |

All **36 source-only cases** enter old destination confirm/release after
the completed grace period and held snapshot. Old release entry occurs
**3.11019–11.18645 ms after grace completion**. In the 12 whole-buffer cases
with source-only handling, not even a `get` entry announced that move: the
old binding simply appears in another queue. No old callback was running
when the grace wait began. All 36 destination-rebinding controls enter new
methods later. Across all cases there are **48 old get entries**,
**60 old and 156 new confirm entries**, and **36 old and 84 new release
entries**. Source suffix reads account for 96 new confirms and 48 new
releases before grace; the destination calls in the table account for the
rest. Each nonempty buffer is confirmed on one/two reads and released once.

Row 36 moves a seven-byte file-backed buffer in full: source empty,
destination count 3, no get/release, and old version 1. File closure leaves
count 1. After the source closes and a 64.39606 ms grace completes, the
destination enters old release 3.14543 ms later. Row 48 moves just one byte:
one old get, two queued buffers sharing the page, then a new source release
and an old destination release 3.11700 ms after grace. Rows 42 and 54 edit
the destination explicitly and have only new final calls.

All 36 file-backed destinations return the changed first byte `@` and all
anonymous destinations return `#`. Every source suffix and following
destination byte is `#`. Every complete source/destination history matches:
**98,880 bytes returned, 144 EOFs, zero source/history errors**. The two
histories partition the seed; unlike `tee`, no byte is duplicated. There
are no packet buffers, retries, later writes or capacity waits. Eventual
physical-page freeing is not observed.

## Native timings

| Transfer | Edit | Cases | Splice, ns | Bind ioctl total, ns | Bracketed stores total, ns | Native grace, ns |
|---|---|---:|---|---|---|---|
| whole | source only | 12 | 1020–3060 | 0 | 0 | 5643060–348104830 |
| whole | every live buffer | 12 | 930–3210 | 780–1260 | 30–40 | 82215780–484590040 |
| one byte | source only | 12 | 1470–30140 | 840–1010 | 30–40 | 114511390–464897810 |
| one byte | every live buffer | 12 | 1510–46660 | 1600–2320 | 60–70 | 106098830–515828470 |
| half | source only | 12 | 1350–32830 | 830–1110 | 30–40 | 3879850–466384410 |
| half | every live buffer | 12 | 1430–3100 | 1570–2360 | 60–70 | 4093880–338855400 |

Splice intervals bracket only that native syscall, including wrapper counting
where the partial path invokes it. Bind totals add separate ioctls, including
lookup, locking and observations; store totals bracket pointer assignments
after locking. Grace timestamps bracket `synchronize_rcu` before taking pipe
locks. Native grace waits range **3.87985–515.82847 ms** and requested 3 ms
holds are observed as **3.09543–11.16588 ms**. Outliers remain in the CSV.
Source setup, mutation/verification, snapshots and serial printing are outside
the transfer interval. No complete switching pause, ordinary-call overhead
or throughput comparison is measured.

## What it teaches and limits

[Native `splice_pipe_to_pipe`](../../../../../kernel/fs/splice.c) copies the entire
buffer into the destination on its whole-buffer branch, clears the source
`ops` field and advances its tail without get or release. Its partial branch
calls `get`, copies the buffer, changes lengths/offsets and clears merge/gift
flags on the copy. [Pipe reads](../../../../../kernel/fs/pipe.c) later call methods
from the accessed buffer's table. The measured entries exercise those
unchanged native paths.

A record of reference acquisition/release calls alone does not describe the
whole-buffer change of queue ownership. The runtime's effect ownership and
rebinding must account for moves as well as copies and further descendants:
an original buffer can disappear from its queue while its old call target
remains at the destination. A split adds a second independently stored
binding, so editing the source cannot update it. The safety obligations
remain in [the design](../../../../../docs/design.md); this is a diagnostic of
those obligations, not a product implementation or general proof.

All wrapper tables and native code remain resident. The control descriptor
pins the module while its tables are used; the destination is drained and
closed before that descriptor closes and the runner removes the module.
Edits are sequential without concurrent pipe users. There is no compiled
eBPF replacement, BTF migration, code unloading, publication-race protocol
or proof that all moved objects can be found in a whole kernel.

## Retained evidence

Run a has `build.log.gz`, `client-first-failure.cpp.gz` and
`compiler-qemu.txt.gz`: **three files, 3,708 bytes**. The runner failed before
writing commands or starting QEMU. Run b has `build.log.gz`, `console.log.gz`,
`commands.json.gz`, `summary.txt.gz` and `compiler-qemu.txt.gz`:
**five files, 51,751 bytes**. Both directories are covered by this analysis
and its adjacent CSV. Only run b's losslessly compressed commands/summary
duplicates are removed after publication; all eight gzip files remain.

Row 0's mouse notice splits `file_closed_q1_len=` from its existing value 7.
[The extractor](extract.py) removes only that exact observed insertion from
the parsing view and records the fragment and row index in the CSV. It
supplies no digit or field; raw console data is unchanged. Every case retains
all 307 raw fields and four derived fields. The failed-run option emits the
host failure only when that actual archived failure is supplied. Fresh
extraction is compared byte for byte before publication. No whole-image
batch ran.
