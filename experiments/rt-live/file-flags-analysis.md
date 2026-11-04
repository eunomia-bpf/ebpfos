# Shared OFD flags across a pending component inverse

The per-process file component now checks a shared-state obligation at every
cold rollback attempt: **O_APPEND must be clear before restoring file bytes or
length**. The previous snapshot inverse checked this only at capture and
required flags to stay stable until recovery completed. KVM demonstrates what
happens when a peer violates that premise: the inverse returns0 and claims
16KiB restored, but Linux appends those bytes and grows the file16→32KiB.
The original first byte remains changed. Three negative-control checks fail;
this is a cold-helper counterexample outside its earlier stable-flags contract,
not a compiled Linux-body differential failure.
[Before-fix observations](../../archive/experiments/rt-live/file-flags-data/before-fix-probe.csv),
[control outcomes](../../archive/experiments/rt-live/file-flags-data/probe-outcomes.csv),
[diagnostic source](file_append_probe.cpp).

The generic [snapshot helper](file_snapshot.h) now reads the current OFD flags
before any restore changes size, writes data, or advances its completed byte
cursor. O_APPEND returns−EOPNOTSUPP with the journal intact. This removes the
need to keep flags stable **between** attempts. Flag writers must still be
serialized with each capture/restore invocation: the flag read is not an atomic
check-and-write operation. The completed file-byte prefix must remain unchanged
until recovery succeeds. These remain caller-established quiescence obligations.
No syscall-specific routing handler, ABI, class-layout or kernel change is added.

## Actual peer interleaving and recovery

The [controller](file_flags_demo.cpp) extends the preceding
[file-byte/length journal](file-journal-analysis.md). Two co-running process
groups retain16 bindings each,26 independently loaded graphs and four live
aliases of one inode/page cache and shared OFD. Group0 uses the existing eager
mmap policy, group1 demand mapping; the original resize body is shared. Their
file tables have split, but shared OFD flags and cursor remain common state.
Both groups perform64 checked write/alias rounds and their eight-round BusyBox
copy/compare/remove workloads. No scheduler policy is exercised.

A native-to-component effect trial shrinks the file through compiled ftruncate.
Both groups witness the removed tail via actual SIGBUS children; group1 regrows
through its own compiled entry. The four retained mappings see zero tail pages.
A real RLIMIT_FSIZE interrupts the inverse after12,288 bytes. The journal keeps
its prefix and candidate lease, refuses commit, and refuses a forked copy's undo.

After the file-size limit is repaired, group1 sets O_APPEND on their shared OFD
and acknowledges that it has stopped changing flags. Group0 observes it and
twice attempts the pending inverse. Both attempts return−EOPNOTSUPP; file size
stays16KiB, the restored12KiB prefix and pending zero tail stay intact through
both group0 aliases, and the shared offset stays64. The actual effect journal
remains active and still refuses commit. Group1 clears the flag and acknowledges
quiescence. The next attempt restores the remaining4KiB and then restores native
selection. Both groups subsequently validate the entire original snapshot
through all four aliases. The unrelated descriptor that reused the snapshot's
source fd stays unchanged. Native-bound length-growth refusal/recovery controls
from the preceding step also pass.
[Shared-flag observations](../../archive/experiments/rt-live/file-flags-data/shared-flags.csv),
[all effects](../../archive/experiments/rt-live/file-flags-data/effects.csv),
[compatibility obligations](../../archive/experiments/rt-live/file-flags-data/compatibility.csv).

## KVM evidence and unchanged execution scope

Three final, separate KVM boots—native, observed compiled and probe-free
compiled—each pass3,944 child checks plus six descriptor-table and six task-policy
checks, errors0. Each compiled arm matches3,928 native child observations and
all12 supervisor observations. Sixteen owner/selector/refusal controls receive
no native-equivalence credit: their native-arm values are control receipts.
The standalone fixed native diagnostic passes all18 checks, including refusal
without appending followed by successful retry after flag repair. Its calls
supply no compiled-entry witness. The before-fix native diagnostic remains
separate and intentionally returns1.
[Arms](../../archive/experiments/rt-live/file-flags-data/arms.csv),
[differential accounting](../../archive/experiments/rt-live/file-flags-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-flags-data/control-scope.csv),
[fixed diagnostic](../../archive/experiments/rt-live/file-flags-data/fixed-probe.csv),
[BusyBox](../../archive/experiments/rt-live/file-flags-data/busybox.csv).

All four boots use the same retained L1-enabled Linux7.1.8#6 image,4 CPUs/2GiB,
with TSC before/after. The native arms load no target graphs; they are separate
boots of the retained image, not newly built upstream-stock kernels. The image,
compiler, verifier, budgets, registrations, task selector and all26 target object
files are unchanged. Only the native cold inverse and test controllers change.
The new F_GETFL is rollback work, not ordinary component-call work. No timing
study or new latency/zero-total-overhead claim is made.
[Images](../../archive/experiments/rt-live/file-flags-data/images.csv),
[actual versions](../../archive/experiments/rt-live/file-flags-data/versions.csv),
[identical hot objects](../../archive/experiments/rt-live/file-flags-data/hot-objects.csv).

Actual entry counters record942 compiled calls across eight distinct exports,
including eight ftruncate calls and129 dup3 calls. Sixteen exports per group are
bound; eight remain unobserved. Both compiled boots retire26→16→0 graph IDs
while both workers remain alive, with all156 lifetime observations passing.
Observers and producer descriptors close before these observations.
[Bindings](../../archive/experiments/rt-live/file-flags-data/compiled-bindings.csv),
[calls and blank median/tail cells](../../archive/experiments/rt-live/file-flags-data/per-call.csv),
[observed retirement](../../archive/experiments/rt-live/file-flags-data/compiled-lifetime-counts.csv),
[probe-free retirement](../../archive/experiments/rt-live/file-flags-data/leases-lifetime-counts.csv).

The last frozen whole-image named union remains3,037; this step adds0 names and
runs no whole-image batch. The largest common RT cohort remains2,518;the named
union is not one jointly resident kernel. The guard applies to every caller of
the generic snapshot inverse and turns this demonstrated flag incompatibility
into an explicit refusal. It does not infer all shared-state invariants or
prove arbitrary interleavings. The policies still share one original native
allocator/resize implementation. Kernel workers/IRQ propagation, two independent
replacement stateful algorithms, metadata/sparse/PTE rollback, layout migration
and process-death recovery remain open. General PoCs5/6 remain unaccepted with
their closed timebox; the previous SQLite usefulness result keeps its own scope.
[Headline](../../archive/experiments/rt-live/file-flags-data/headline.csv).

Raw output: `results/rt-append-rollback-20261018-01/`. `outputs.zip` preserves all
four guest cohorts, actual failed diagnostic, old helper and binary, final
compiler receipt, serial/command records and environment. `inputs.zip` contains
final controllers/binaries, unchanged target objects/fields, frozen users source
and transport closure, and recipes. Image and SDK build dependencies remain in
the preceding retained resize replay. Archives have unique members and pass CRC;
expanded raw paths become historical after post-push retirement.
[Archives](../../archive/experiments/rt-live/file-flags-data/archives.csv),
[retained replay dependencies](../../archive/experiments/rt-live/file-flags-data/replay-dependencies.csv).

Post-push cleanup retired433 owned files/15,278,080 allocated
bytes:the scoped append-rollback build,expanded four-boot raw and old diagnostic
binary. Six retained replay/image paths are SHA-identical;two new archives have
unique members and pass CRC. Post-retirement archive readback recovers all
11,832 passing final child checks and the old32KiB append counterexample. Two
RT build roots remain. [Cleanup](../../archive/experiments/rt-live/file-flags-data/cleanup.csv),
[retained paths](../../archive/experiments/rt-live/file-flags-data/retained.csv),
[post-retirement readback](../../archive/experiments/rt-live/file-flags-data/cleanup-readback.csv).
