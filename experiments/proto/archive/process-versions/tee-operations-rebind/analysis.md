# A copied operations pointer remains an independent future call target

Execution: `results/px1-tee-operations-rebind-20261010a/`. The adjacent
[measurements.csv](measurements.csv) contains all 72 cases, three result
records and two exact console-reassembly records: **77 records, 61,804 bytes**.
The first native build, first KVM execution and first extraction all passed.
There was no guest rerun or failed build. Raw output remains compressed.

## What ran

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) built
[probe.c](probe.c) against `.build/kvm-test-kernel-x86_64` with Kbuild `-j2`,
compiled [client.cpp](client.cpp) with static GCC C++17, and booted the existing
`arch/x86/boot/bzImage` using QEMU `-enable-kvm -cpu host -smp 4 -m 512`.
The kernel image was read directly; no kernel source, image, canonical IR or
BTF was changed or copied. All new code lives under this prototype. No BPF
compiler, verifier or JIT ran, and product code is untouched.

The guest reports `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. GCC/G++ are `13.3.0`
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`); GNU ld is `2.42`; QEMU is `8.2.2`
(Debian `1:8.2.2+ds-0ubuntu1.18`). Compressed compiler output is retained.

The console selects `kvm-clock` at 0.756679 s and records the out-of-tree
module taint at 1.241788 s. A mouse discovery message at 1.411313 s and a
CPU 3 clocksource watchdog timeout at 2.422396 s split client records. No
clocksource switch follows the initial selection, and no TSC instability,
`WARNING:`, `Oops:` or `kernel BUG` appears. These timings describe this
instrumented guest, including scheduling outliers, not general bounds.

## Setup and measured calls

Each case creates a fresh memfd containing 4096 `#` bytes and two ordinary
pipes of 8192-byte capacity. The original receives 1, 7 or 4096 bytes from a
normal write or from an actual file-to-pipe splice. File-backed seeds begin
at offset 17, 123 or 0, respectively; anonymous seeds begin at offset 0.

The module saves the original native operations table for this case and
installs its old table in the original buffer. It defines two distinct,
immutable tables, each with separate `get`, `confirm`, `release` and
`try_steal` entry functions. These increment per-version counters; confirm
and release also record entry timestamps. The functions then delegate to the
case's original Linux method. When the native anonymous table has no confirm
method, the wrapper returns zero; a counted confirm is a real wrapper entry,
not a claim that anonymous Linux buffers had a native confirm method. No
steal operation occurs. Both tables use the same underlying native methods.

Three methods each cover 24 cases:

| Method number | Table edit | Original after edit | Duplicate after edit |
|---|---|---|---|
| 0 | edit original after `tee` | new | old |
| 1 | edit original and duplicate after `tee` | new | new |
| 2 | edit original before `tee` | new | new |

`tee` is the real Linux system call. There is no replacement duplication
implementation or metadata simulation. The module edits only each selected
buffer's `ops` field under its pipe mutex, with no concurrent users touching
the two fresh queues during edits. In method 1 the two edits are sequential;
no operation observes the intermediate state. This does not measure atomic
publication under concurrent duplication or reads.

The client changes the selected source-file byte to `@` and verifies all
4096 file bytes. It closes the source file, completes an actual native
`synchronize_rcu()` outside the pipe locks, and holds for 3 ms. It closes both
pipe writers, consumes one byte from the selected first pipe, drains its
remainder to EOF, snapshots both queues, and does the same for the other.
The module permits the case to end only after both queues are empty. The
client checks each complete string, not just returned byte totals.

The eight recorded snapshots are installation, before duplication, after
duplication, after edits, after grace, after hold, after the first complete
drain, and after both drains. There are 576 recorded snapshots and 96 bind
ioctls, totaling **672 successful control calls**. Two seed kinds, three edit
methods, three sizes, two drain orders and two repetitions give **72 cases**.
The ioctl temporarily holds references to both reader files, but never adds
a page reference. It observes actual queued buffers and does not retain
either reader across calls. Both pipes use the same fixed lock order in
this sequential diagnostic; no task uses reversed pipe pairs.

## Results

All methods preserve the seeded metadata except the selected table pointers.
Anonymous buffers begin with flags 16 (`CAN_MERGE`); file-backed buffers begin
with flags 0. Every `tee` copy has flags 0, matching native clearing of merge
and gift flags. Anonymous page counts are 1 before and 2 after duplication;
file-backed counts are 3 before and 4 after duplication. The extract uses
the observed baseline rather than assuming every reference is a pipe owner.
After the source file closes, both queues observe reference count 2, no
file-cache mapping, and their chosen table versions. Grace and hold change
neither the queued bytes nor those bindings. After draining one queue, the
other retains its full seed with reference count 1.

| Edit | Cases | `get` entries old/new | Confirm entries old/new after grace | Release entries old/new after grace | Cases entering old release after grace |
|---|---:|---|---|---|---:|
| original after duplication | 24 | 24 / 0 | 40 / 40 | 24 / 24 | 24 |
| both after duplication | 24 | 24 / 0 | 0 / 80 | 0 / 48 | 0 |
| original before duplication | 24 | 0 / 24 | 0 / 80 | 0 / 48 | 0 |

There are **48 old and 24 new get entries**, all during duplication before
the grace period. Before reading, both versions have zero confirm/release
counts in every case. Reading and consumption produce **40 old and 200 new
confirm entries**, and **24 old and 120 new release entries**. A one-byte
buffer needs one read; larger buffers need the initial one-byte read plus
one remainder read, each of which calls confirm. Every consumed buffer calls
release once. All counts and timestamps match the actual table version in
the accessed queue; both drain orders pass.

For method 0, old release entry occurs **3.09317–3.19881 ms after native grace
completion**. The old confirm and release entries are later than the held
snapshot and the start of draining. They are future calls from a still-live
buffer, rather than callbacks already running before the switch diagnostic.
The two control methods eliminate these old read/release entries in this
bounded, sequential setup.

Rows 36 and 38 illustrate file-backed one-byte buffers. In row 36, the
original drains first through new confirm/release, leaving the duplicate
queued with old table version 1 and reference count 1. It then enters old
confirm/release, with old release entry 3.10036 ms after grace completion.
Row 38 drains the duplicate first: old release occurs while the original
still has the new table queued, 3.12845 ms after grace completion. The result
therefore does not depend on destroying the original queue before the old
duplicate is used. Rows 48 and 60 show the two controls: both queues use
version 2 and both releases enter the new wrapper.

All 72 file-backed pipe histories (two pipes in each of 36 cases) observe
the changed first byte `@`. All 72 anonymous pipe histories retain `#`.
Every subsequent byte is the expected `#`. Both queues return every seeded
byte: **196,992 bytes total**, zero history/source errors, **144 EOFs**, and
144 final empty queues. There are no packet buffers, retries, tail writes or
capacity waits. Physical page freeing after consumption is not observed.

## Timings

| Edit | Cases | Bind ioctl total, ns | Bracketed stores total, ns | `tee`, ns | Native RCU grace, ns | Observed 3 ms hold, ns |
|---|---:|---|---|---|---|---|
| original after duplication | 24 | 640–970 | 30–40 | 660–11560 | 3349490–8842950 | 3088820–3172990 |
| both after duplication | 24 | 1280–1840 | 60–80 | 670–2860 | 3300020–4253100 | 3092470–3137790 |
| original before duplication | 24 | 780–1470 | 30–40 | 560–2250 | 3308780–4348330 | 3090370–3141960 |

Bind ioctl totals include file lookup, lock acquisition and both-queue
observations. The store totals add only the kernel timestamps bracketing
each pointer store, after locks are acquired. Method 1 adds its two separate
ioctl/store intervals. These small instrumented intervals are not a measured
complete switching pause. `tee` samples include wrapper counting and native
reference acquisition, but exclude seeding, mutation, snapshots and serial
printing. Grace timestamps bracket `synchronize_rcu` before either pipe lock.
The held interval is between the grace and hold snapshots. The combined
two-queue drain interval includes the intervening snapshot and ranges
2980–21710 ns; it is not an ordinary-call overhead benchmark.

## What it teaches and limits

[Native `link_pipe`](../../../../../kernel/fs/splice.c) calls the source `get`
method, copies the pipe-buffer structure into another queue, and clears the
duplicate's merge/gift flags. The page reference is shared; the two `ops`
fields are distinct stored values. Assigning the original field later does
not update the field previously copied into the duplicate.
[Native pipe reads](../../../../../kernel/fs/pipe.c) call confirm on the buffer
they read, then release when it is consumed. The
[pipe helpers](../../../../../kernel/include/linux/pipe_fs_i.h) load that buffer's
table to make each call. The measured callback entries exercise these
unchanged paths after the native grace period.

For the compiled runtime, the implication is that effect ownership and
rebinding must cover copied operation-bearing objects, not just the object
where a table was first installed. Entered-call quiescence cannot account
for a future invocation through a copied pointer left in a live queue. This
extends the [earlier lifetime observation](../tee-pipe-buffer-lifetime/README.md)
from retained tables to actual subsequent method calls. The safety
obligations remain in [the design](../../../../../docs/design.md); this prototype
does not add a product mechanism.

All tables, wrapper code and delegated native code remain resident. The
control descriptor keeps the module loaded while the test uses its tables;
both queues are drained and closed before the client closes that descriptor
and the runner removes the module. There is no call through freed code, no
compiled eBPF switch, migration, BTF-generated transformation, whole-call
epoch proof, concurrent table publication or general reclamation protocol.

## Raw output and extraction

Five compressed files are retained in the cited run: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz` and
`compiler-qemu.txt.gz`, totaling **41,153 bytes**. Commands and summary were
compressed losslessly; their uncompressed duplicates remain until this
analysis and CSV are pushed, then only those duplicates are removed.

Two intact kernel insertions split client fields. Row 1's mouse message at
1.411313 s splits `start_old_confirms` between `confir` and `ms=0`. Row 8's
CPU 3 watchdog message at 2.422396 s splits `before_copy_version` between
`ve` and `rsion=0`. [The extractor](extract.py) removes only those exact
observed fragments from its parsing view and records both fragments and row
indices in the CSV. It supplies no missing field or digit, and leaves raw
console data unchanged. Each reconstructed case contains all 240 raw fields
and four derived data fields. Fresh extraction is compared byte for byte
before publication. No whole-image batch ran.
