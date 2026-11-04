# Resumable file-byte inverse for per-process component trials

The [16-export file component](file-resize-analysis.md) now uses a reusable
[cold snapshot inverse](file_snapshot.h) with the existing
[code/effect trial](task_view_effects.h). Two process groups keep their existing
eager/demand mmap policies, one shared inode/page cache and open-file
description, private descriptor tables, and four mapping aliases. A real
`RLIMIT_FSIZE` refusal interrupts rollback after12,288 restored bytes. The
journal retains that prefix and candidate lease, refuses commit, and resumes
the remaining4,096 bytes after repair. A forked journal copy refuses before
undo. This extends the previous manual tail write; it adds **zero globally
linked names** and does not complete the general PoCs5/6.
[Controller](file_journal_demo.cpp), [effect observations](../../archive/experiments/rt-live/file-journal-data/effects.csv).

Three final, separate four-CPU/2GiB KVM boots—native, observed compiled and
probe-free compiled—each pass3,928 child checks and12 supervisor checks, with
errors0. Each compiled boot matches3,914 native child observations plus all six
descriptor-table and six policy observations. Fourteen owner/selector/refusal
controls receive no native-equivalence credit: their native-arm receipts are
placeholders, while the compiled arm executes the actual owner operations.
Both groups complete eight BusyBox copy/compare/remove rounds per boot.
[Arms](../../archive/experiments/rt-live/file-journal-data/arms.csv),
[differential accounting](../../archive/experiments/rt-live/file-journal-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-journal-data/control-scope.csv),
[BusyBox](../../archive/experiments/rt-live/file-journal-data/busybox.csv).

All boots use the exact retained L1-enabled Linux7.1.8#6 image from the preceding
resize step, with TSC before and after. The native boot loads no target graphs;
it is not a separately built upstream-stock kernel. No kernel, verifier,
budget, registration, KOperation, compiler or hot selector changes occur here.
All26 target object files equal their preceding counterparts byte for byte.
The observed arm witnesses942 real calls across eight distinct exports,
including eight ftruncate calls and129 dup3 calls. Sixteen exports are bound
per group,32 bindings total; the other eight exports are unobserved. The legacy
priority queries remain bound and unexecuted; no scheduler policy is exercised.
[Image identities](../../archive/experiments/rt-live/file-journal-data/images.csv),
[actual kernel versions](../../archive/experiments/rt-live/file-journal-data/versions.csv),
[unchanged objects](../../archive/experiments/rt-live/file-journal-data/hot-objects.csv),
[bindings](../../archive/experiments/rt-live/file-journal-data/compiled-bindings.csv),
[per-function calls and empty latency cells](../../archive/experiments/rt-live/file-journal-data/per-call.csv).

## Ownership and the interrupted inverse

The workers first split their shared descriptor table, then initialize private
view owners. Each owner selects its derived component; both workers and the
supervisor release producer and observer-independent source references before
lifetime checks. The workers still share the same original backing OFD and
its file position64. Each initially suspends inside an actual compiled pause
frame; native and compiled stack expectations both pass.
[Sleeping calls](../../archive/experiments/rt-live/file-journal-data/compiled-sleeping.csv),
[descriptor tables](../../archive/experiments/rt-live/file-journal-data/compiled-tables.csv).

After64 rounds of checked peer writes and shared aliases, workload barriers
quiesce all accesses to the backing file. Group0 captures its complete16KiB
byte snapshot through a duplicated O_RDWR regular-file OFD. Capture refuses
O_APPEND (Linux pwrite would append), an insufficient maximum, and a second
capture on an active snapshot. It rejects incomplete capture rather than
accepting a truncated source. The original descriptor used for capture is
closed and reused for the unrelated file; later restoration still reaches
the pinned original inode, and the reused descriptor retains byte90.
The maximum bounds snapshot allocation, not the amount silently restored.

Group0 restores native selection, initializes an owner, and begins one actual
native-to-component effect trial. Its synchronous apply shrinks the file from
four pages to two through compiled ftruncate. Both groups check the retained
prefix and offset; each forks a child that actually receives SIGBUS on the
removed tail. Group1 regrows through its selected compiled entry. All four old
mappings see zero-filled tail pages. Both workers then stop using that graph
before the supervisor requests rollback.

Group0 sets the real file-size soft limit to12KiB and ignores SIGXFSZ for the
bounded test window. The inverse's first pwrite succeeds for12KiB; the next
returns EFBIG. Its byte cursor remains12,288, both aliases expose the restored
prefix and pending zero tail, and the shared OFD position remains64. The
active trial/candidate lease remains, commit returns EOWNERDEAD, and a forked
copy returns EXDEV before invoking the inverse. After restoring the resource
limit, retry writes only the remaining suffix and the existing trial owner
restores native selection. Both journals disarm. There is no old BPF graph
lease in this particular trial: its previous version is native.

A second, explicitly **native-bound cold inverse control** exercises length
restoration separately. It captures the restored16KiB file, shrinks to8KiB,
and limits growth to12KiB. Restoring16KiB refuses EFBIG with byte cursor0 and
inode length8KiB. After limit repair, the same inverse restores the length and
all bytes. Both workers subsequently check their complete original snapshots
through both aliases, unchanged descriptor flags, and offset64. This control
adds no compiled-entry credit.

The helper handles positive short I/O and EINTR until complete, retains its
own OFD and completed prefix on failure, and never changes the shared cursor.
The surrounding effect API supplies task ownership and code rollback ordering;
the inverse and its callback context are caller-owned native bootstrap code.
This is not an automatically inferred or fully compiled effect ledger.
[All final file/effect controls](../../archive/experiments/rt-live/file-journal-data/effects.csv),
[observed child checks](../../archive/experiments/rt-live/file-journal-data/compiled-functional.csv).

## Lifetime, scope and headline

Observers are detached before retirement observations. Both compiled boots
show26→16→0 graph IDs while both workers remain alive: group0's ten private
roots retire after its journal recovers; group1 and the six shared graphs
retire after its owner closes. All156 graph observations pass. A prior three-
boot byte-prefix version also passed3,914 child checks per boot; its outputs
remain separately archived and receive no final length-frontier credit.
[Observed lifetime](../../archive/experiments/rt-live/file-journal-data/compiled-lifetime-counts.csv),
[probe-free lifetime](../../archive/experiments/rt-live/file-journal-data/leases-lifetime-counts.csv),
[earlier controls](../../archive/experiments/rt-live/file-journal-data/earlier-controls.csv).

Compatibility obligations are explicit and checked only within the stated
workload: unchanged representation, original Linux locking/callbacks,
caller-established quiescence, pinned OFDs, task-owned journals and completed
synchronous calls. The snapshot restores file length and bytes; it does not
restore metadata, sparse allocation, PTE residency, external effects or kernel
data layouts. It has no process-death recovery. The policies still share one
native allocator/resize implementation; these are not two independent
replacement stateful algorithms or a general invariant proof. General PoCs5/6
remain unaccepted and their earlier six-hour timebox remains closed. The
previous SQLite usefulness result retains its own declared-catalogue scope.
[Obligations and limits](../../archive/experiments/rt-live/file-journal-data/compatibility.csv).

The last frozen whole-image named union stays3,037 (scheduler289, VFS186,
BusyBox156); this step contributes0 new names. It reuses already-linked
components as requested and runs no whole-image batch. That union is across
named scoped KVM cohorts, not one jointly resident kernel; the largest common
RT cohort remains2,518. No timing study runs: this step adds only cold work,
with unchanged target objects and image. Total existing dispatch/JIT overhead
is not zero or newly measured. Per-call median/tail cells remain blank.
[Headline scope](../../archive/experiments/rt-live/file-journal-data/headline.csv).

Raw output: `results/rt-resize-journal-20261018-01/`. `outputs.zip` preserves all
six actual guest cohorts, serial/command records, compiler receipt and the
first controller binary. `inputs.zip` contains the final controller binary,
unchanged target objects and field files, frozen source/transport closure and
recipes. Image and SDK/build inputs remain in the preceding retained replay;
restore that dependency and the archived users tree to replay the binary
without rebuilding the kernel. Every archive passes CRC and has unique member
names. Expanded raw paths are historical after post-push retirement.
[Replay archives](../../archive/experiments/rt-live/file-journal-data/archives.csv),
[retained prior dependencies](../../archive/experiments/rt-live/file-journal-data/replay-dependencies.csv).

Post-push cleanup retired731 owned files/21,721,088 allocated bytes:the
scoped resize-journal build,expanded six-boot raw and preliminary binary. Both
new archives pass CRC with unique members;all six retained replay/image paths
keep identical SHA256s. Reading outputs.zip after retirement recovers all
11,784 passing final child checks,including both real EFBIG frontiers. Two RT
build roots remain. [Cleanup](../../archive/experiments/rt-live/file-journal-data/cleanup.csv),
[retained paths](../../archive/experiments/rt-live/file-journal-data/retained.csv),
[post-retirement readback](../../archive/experiments/rt-live/file-journal-data/cleanup-readback.csv).
