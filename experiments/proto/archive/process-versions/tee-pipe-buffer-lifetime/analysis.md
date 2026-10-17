# A duplicate queue keeps its page and operations past closure and RCU

The execution is `results/px1-tee-pipe-buffer-lifetime-20261010a/`. The adjacent
[measurements.csv](measurements.csv) contains 96 cases, client/module/derived
results, one host-extraction failure and four console-reassembly records:
104 records, 59,278 bytes. The first native build and first KVM execution
passed. The initial host extractor rejected a reference-count assumption;
its source and failure log are retained, and no guest rerun was needed.

## What ran

The unchanged [small KVM runner](../../runtime/rcu-function-switch/run.py) built
[probe.c](probe.c) against `.build/kvm-test-kernel-x86_64`, compiled
[client.cpp](client.cpp) as a static C++17 program, and booted the existing
`arch/x86/boot/bzImage` directly with QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. No kernel source or image was changed
or copied, and no canonical IR or BTF was used or copied. The native diagnostic
lives only under this prototype; product code is untouched.

Guest identity: `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. GCC/G++ are `13.3.0`
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`); GNU ld is `2.42`; QEMU is `8.2.2`
(Debian `1:8.2.2+ds-0ubuntu1.18`). No BPF compiler, verifier or JIT ran.

The serial log records switching to `kvm-clock` at 0.924382 s, native module
taint at 1.769235 s, and a CPU 3 clocksource watchdog timeout at 3.114929 s.
At 4.114922–4.115760 s it marks TSC unstable due to inter-CPU skew and reports
CPU1/CPU0 cycle values. The selected clock remains `kvm-clock`; no subsequent
clocksource switch appears. There is no `WARNING:`, `Oops:` or `kernel BUG`.
All messages and timing outliers are retained. Timings describe this guest,
not bounds or a stable performance comparison.

## Setup and observations

Each case populates a fresh memfd with 4096 `#` bytes and creates two ordinary
pipes with 8192-byte capacity. The original pipe receives a one-byte,
seven-byte or full-page seed either by normal `write()` or by actual
file-to-pipe `splice()`. File-backed seeds use offset 17, 123 or 0,
respectively; copied seeds have pipe-buffer offset 0. A first native snapshot
captures the actual page/table addresses as integers and records metadata
and `page_ref_count` without taking a page reference.

The client then calls either `tee(original_reader, survivor_writer, size, 0)`
or an independent `write()` of the same known bytes to the survivor. The
latter is a control for a separate page, rather than an implementation of a
copying pipe operation. Two snapshots inspect the original and survivor,
including pointer equality with the captured page and operations table.
No source buffer is consumed by duplication.

The client changes the selected memfd byte to `@` and verifies the entire
4096-byte source file. It closes both original pipe descriptors and the
source file, with both close orders tested. Snapshots after each closure
observe the surviving queue. A separate ioctl calls native
`synchronize_rcu()` and records its entry/return timestamps before inspecting
the same queue. The client waits 3/20 ms and snapshots again. It then closes
the survivor writer, reads one byte, snapshots the remaining buffer, and
drains it to actual EOF. A final empty-queue snapshot completes the case.

The module holds a reader file reference only within each ioctl. It locks the
actual pipe mutex during inspection and completes the grace period before
acquiring that mutex. Its saved addresses are never dereferenced or invoked;
only the current, queued buffer supplies page access and operations. There
is no retained module page reference or source-file reference, so the
observations do not create an extra page holder across snapshots. The
survivor page in an independent-write control was allocated before the
original owners close, avoiding a later page allocation in these comparisons.

Two seed kinds, two duplication methods, three sizes, two close orders, two
holds and two repetitions give **96 cases and 864 native snapshots**. Each
survivor has one queued buffer before reading. No transfer waits for pipe
capacity, and no operation restarts. All code stays resident.

## Measured ownership

| Original seed | Duplication | Cases | Original page refs before/after duplication | Survivor shares original page | Survivor flags | Stored methods after grace |
|---|---|---:|---|---|---:|---|
| anonymous write | `tee` | 24 | 1 → 2 | yes | 0 | same release table, no confirm |
| anonymous write | independent write | 24 | 1 → 1 | no | 16 | same anonymous table, no confirm |
| file splice | `tee` | 24 | 3 → 4 | yes | 0 | same confirm/release table |
| file splice | independent write | 24 | 3 → 3 | no | 16 | separate anonymous table, no confirm |

Every `tee()` adds exactly one reference to the measured baseline. The
original buffer's bytes, length, offset and flags are unchanged. `tee`
preserves page/table addresses and file offsets, but clears
`PIPE_BUF_FLAG_CAN_MERGE` on the duplicate. Thus even duplicated anonymous
buffers have flags 0 while the original anonymous buffer retains flags 16.
The independent write creates its own anonymous page with flags 16. Sharing
an operations table alone does not establish page sharing: both anonymous
controls use the same native table on separate pages.

The reference sequences for the shared survivor are:

| Original seed | Close order | Before duplication | After `tee` | After first close | After both close | After grace and hold |
|---|---|---:|---:|---:|---:|---:|
| anonymous | original pipe, file | 1 | 2 | 1 | 1 | 1 |
| anonymous | file, original pipe | 1 | 2 | 2 | 1 | 1 |
| file-backed | original pipe, file | 3 | 4 | 3 | 1 | 1 |
| file-backed | file, original pipe | 3 | 4 | 2 | 1 | 1 |

Each sequence covers 12 cases. Independent-write survivors have reference
count 1 throughout both closures, grace and hold. All 96 survivors have no
file-cache mapping after both original owners close. Their stored operations
and queued bytes remain unchanged across the grace period and hold. All 48
`tee` survivors still match the original page/table; all 24 file-page `tee`
survivors still have confirm and release methods. The native page reference
survives because another queue owns it, irrespective of completed RCU readers.

Row 56 illustrates a seven-byte file-backed seed closed original-pipe first:
references go 3 → 4 → 3 → 1 and stay 1 after a 66.19627 ms grace period and
3.11550 ms observed hold. The captured file operations remain queued. Row 60
uses file-first closure: 3 → 4 → 2 → 1, then a 65.48273 ms grace period and
3.12168 ms hold. Both first reads return `@`; both retain six `#` bytes for
the following read.

All 24 file-page duplicates return the changed source byte. Independent
writes and anonymous seeds return the original `#`, including anonymous
seeds duplicated by `tee`, because their page does not alias the memfd.
Each survivor returns its full seed length, totaling **131,328 bytes**, with
no loss. After a one-byte read, one-byte buffers disappear; longer buffers
retain exactly `size-1` bytes at `offset+1`, with reference count 1 and the
same methods. Every remaining string matches the expected repeated `#`
bytes, every source-file comparison passes, all 96 pipes reach EOF, and all
96 final queues are empty. Eventual physical-page freeing was not measured.

## Host extraction failure and reference-count limits

The first extractor incorrectly assumed that a file-backed page had exactly
two initial references. It rejected row 48's actual count **3** after the
native execution had passed all 96 cases. Its unchanged source and a captured
repeat of the same host failure are archived as
`extract-first-failure.py.gz` and `extract-first-failure.txt.gz`. The CSV
records actual 3 versus assumed 2. The guest module/client needed no change.

The corrected [extractor](extract.py) uses the observed baseline, checks the
increment caused by `tee`, and keeps all raw counts. These samples have two
non-pipe references before duplication for every file-backed seed, compared
with zero for anonymous seeds. File close removes two references from the
shared survivor in each file-backed `tee` case; original-pipe close removes
one. A total reference count is not a count of pipe buffers or descriptors.

[Shmem cache insertion](../../../../../kernel/mm/shmem.c) adds cache references and
queues a folio for LRU insertion. [LRU batching](../../../../../kernel/mm/swap.c)
also takes a folio reference in `__folio_batch_add_and_move` until the batch
is processed. A deferred LRU reference is therefore a plausible contributor
to the extra initial count, but this experiment did not instrument batch
membership and does not identify every initial holder. The durable result
is the measured duplication increment and the surviving queued reference,
rather than a guessed fixed baseline. The host-failure CSV record is emitted
only for a run containing the archived failure.

## Native timings

Duplication intervals bracket only the native `tee` or independent `write`.
The original-pipe close interval brackets closing both original descriptors;
the file interval brackets its `close`. Native grace timestamps bracket
`synchronize_rcu` inside the module, outside the pipe mutex.

| Original seed | Duplication | Cases | Duplication, ns | Original pipe close, ns | Source file close, ns |
|---|---|---:|---:|---:|---:|
| anonymous | `tee` | 24 | 710–2470 | 1470–9270 | 3290–137410 |
| anonymous | independent write | 24 | 620–103700 | 1660–4480 | 3480–15550 |
| file-backed | `tee` | 24 | 610–1770 | 1420–3810 | 3430–15350 |
| file-backed | independent write | 24 | 1010–5350 | 1960–4100 | 3500–11190 |

Completed grace periods range **5.45962–73.19402 ms**. Requested 3 ms holds
last **3.10870–3.32573 ms** between snapshots; requested 20 ms holds last
**20.11285–20.27833 ms**. Time from the snapshot after both owners close to
the final held snapshot, including grace and hold, is **8.78669–76.09318 ms**
for the 3 ms group and **84.35981–93.33931 ms** for the 20 ms group. Each hold
group has 48 cases. The page and operations remain queued at the end of every
interval.

These samples include syscall work and guest scheduling. Source population,
mutation/verification, diagnostic snapshots and serial printing are outside
the duplication interval. All outliers remain in the CSV. No ordinary-call
benchmark, complete copying throughput comparison, component publication or
old-code retirement time was measured.

## What it teaches and limits

[Linux's `link_pipe`](../../../../../kernel/fs/splice.c) obtains another page
reference through the source buffer's `get` method, copies the buffer to the
other pipe and clears merge/gift flags there. The copied operations table
can be used when that second buffer is later confirmed or released, after
the original pipe has disappeared. A grace period is not an inverse of this
live queue reference.

The switching runtime must track operation-bearing objects produced by
handoff and duplication, alongside the originating registration or object.
Closing that original object and draining entered calls does not remove a
stored method in another live queue. This is an implication of the measured
native references and methods, not an executed reclamation protocol. The
prototype never unmaps old code, rebinds tables or migrates layouts; it
does not demonstrate compiled eBPF replacement, BTF migration, per-process
views, verifier admission or general concurrent lifetime correctness.

## Raw output and extraction

Seven compressed files are retained under the cited run: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz`,
`compiler-qemu.txt.gz`, `extract-first-failure.py.gz` and
`extract-first-failure.txt.gz`: **45,613 bytes**. Commands/summary originals
were compressed losslessly and retained until publication; only those
uncompressed duplicates are removed after this analysis and CSV are pushed.

Four kernel messages split intact records. Row 16's CPU 3 watchdog message
at 3.114929 s splits `origin_after_flags`. Row 28's TSC instability messages
split `remaining_observed_ns`, its value and the space before `first_byte`.
The recorded number is rejoined from `36863498` and `70`; no digit is supplied.
The extractor removes only those four exact insertions from its parsing view
and commits their fragments and row indices as CSV records. Raw console data
is unchanged. The reconstructed 96 case records contain all 129 raw fields,
plus derived ownership and timing data. Re-extraction matched byte for byte.
No whole-image batch or second KVM execution was run.
