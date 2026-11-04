# File inverse completion across uncertain code restoration

The existing cold effect journal passes the next failure boundary on the
21-export per-process file component: the **16KiB byte inverse completes**, then
code restoration first refuses before dispatch and next executes but loses its
reply. Recovery does not replay the inverse. Both process groups retain their
shared inode, page cache and OFD; all four mapped aliases finally match the
snapshot. No runtime implementation fix was needed. The fixture adds these
failure controls and the journal comment makes its existing completion rule
explicit. [Source](file_operations_demo.cpp), [journal](task_view_effects.h),
[effect checks](../../archive/experiments/rt-live/file-selection-recovery-data/compiled-effects.csv).

The first manager has a frozen request map: user update returns−EPERM before
dispatch. The second loads the unchanged manager with BPF_F_WRONLY on its
request map: selection executes, then the userspace reply lookup returns−EPERM.
These are actual kernel-enforced transport failures. Neither changes the
ordinary component call path. An independent supervisor inspects a blocked
`pause` at each boundary, after withdrawing all entry observers:

| Checkpoint | Actual task stack | Retained target graphs |
|---|---|---:|
| Inverse complete; selection not dispatched | compiled `__x64_sys_pause` | 31 |
| Native selection executed; reply lost | native `__x64_sys_pause` | 31 |
| Explicit recovery acknowledged | native | 21, then0 after the peer restores |

Both compiled boots reproduce those stacks and **31→31→31→21→0** graph counts.
The pending journal keeps its candidate descriptor even when actual execution
has returned to native. Its previous selection is native, represented by−1;
this particular trial does not have a second compiled backup descriptor.
Commit refuses−EOWNERDEAD and close refuses−EBUSY while recovery is pending.
The inverse callback runs once on the completion attempt, and neither the lost
reply nor the healthy retry invokes it again. Its four total calls are the
preceding EFBIG refusal, two O_APPEND refusals and the successful completion.
[Dispatch controls](../../archive/experiments/rt-live/file-selection-recovery-data/compiled-pending-selection.csv),
[graph lifetime](../../archive/experiments/rt-live/file-selection-recovery-data/compiled-lifetime-counts.csv),
[probe-free lifetime](../../archive/experiments/rt-live/file-selection-recovery-data/leases-lifetime-counts.csv).

Three separate four-CPU/2GiB KVM boots—native, observed compiled and probe-free
compiled—each pass **4,616 child checks and14 supervisor checks**, errors0.
Each compiled boot matches4,588 native child observations and all12 descriptor
and policy observations. Twenty-eight common controller receipts are excluded
from equivalence credit: native has no task-view transport to fail. Its two
pause checkpoints run normally through native Linux. The six compiled-only
merge refusal controls and two supervisor dispatch controls are separate.
The two compiled boots pass310 target-lease observations. All ten manager
loads report56,389 processed instructions under the unchanged1,000,000 limit.
[Arms](../../archive/experiments/rt-live/file-selection-recovery-data/arms.csv),
[differential](../../archive/experiments/rt-live/file-selection-recovery-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-selection-recovery-data/control-scope.csv),
[manager loads](../../archive/experiments/rt-live/file-selection-recovery-data/manager-verifier.csv).

All32 candidate target objects, their23 field files, manager, observer and
manifest remain byte-identical to the preceding file-component step. Five
eligible VFS arrivals still bind after the `sync_file_range2` x86 syscall-table
refusal. Each group retains21 exports;13 unique entries have observed calls.
The observed boot records1,692 calls before observer withdrawal, including48
BusyBox fallocate/fsync/fdatasync calls; the later compiled pause is evidenced
separately by its stack. No new timing study runs, and median/tail costs remain
blank. WK's committed status readback is **3,089 whole-image linked names**;
this scoped step adds zero names and performs no whole-image batch. A named
union is not one jointly resident set. [Unchanged inputs](../../archive/experiments/rt-live/file-selection-recovery-data/unchanged-execution-inputs.csv),
[BusyBox calls](../../archive/experiments/rt-live/file-selection-recovery-data/busybox-entry-calls.csv),
[per-call status](../../archive/experiments/rt-live/file-selection-recovery-data/per-call.csv),
[headline source](../../archive/experiments/rt-live/file-selection-recovery-data/headline.csv).

The oracle boots the same retained L1-enabled **Linux7.1.8#6** image separately,
with no target programs loaded; it is not a freshly built upstream-stock
kernel. The image and its checksum are reused from
`results/rt-file-growth-20261018-01/execution-image/`. Original native logic
below checked kfunc boundaries remains native at this stage. The inverse still
requires quiescent alias users and a stable completed byte prefix; it restores
bytes and length, not sparse allocation, metadata, PTE residency, arbitrary
kernel layouts or effects after process death. The eager/demand mmap versions
still share original allocator/file logic. This does not establish two
independent replacement stateful algorithms or accept general PoCs5/6; their
closed timebox and the prior usefulness experiment's limited result remain.
[Compatibility obligations](../../archive/experiments/rt-live/file-selection-recovery-data/compatibility.csv),
[image](../../archive/experiments/rt-live/file-selection-recovery-data/replay-image.csv),
[actual versions](../../archive/experiments/rt-live/file-selection-recovery-data/versions.csv).

Raw output: `results/rt-file-selection-recovery-20261018-01/`. CRC-checked
`inputs.zip` retains the exact controller source/binary, all target objects,
manager, SDK and scoped build/KVM/collector recipes; `outputs.zip` retains all
three KVM commands, serial streams, output archives and extracted receipts,
including both actual pending stacks. Reproduction uses the retained preceding
execution image and the installed LLVM18.1.3 userspace toolchain. Expanded
build/raw duplicates retire only after this analysis and CSVs are pushed.
[Archives](../../archive/experiments/rt-live/file-selection-recovery-data/archives.csv),
[controller compiler](../../archive/experiments/rt-live/file-selection-recovery-data/compiler.csv).

After execution commit `27f2325ea` was pushed, cleanup removed **1,940 owned
files /32,907,264 allocated bytes summed by path** from the completed scoped
build and expanded KVM outputs; this is not a net disk-space measurement.
Both replay ZIPs pass CRC and all four retained paths—the ZIPs and reused image
pair—keep identical hashes. Post-retirement archive readback recovers all13,848
passing child checks and both dispatch controls per boot. One RT input/toolkit
tree remains:289 files,190,100,816 logical bytes/191,172,608 allocated path
bytes,below the3GB cap. [Removed](../../archive/experiments/rt-live/file-selection-recovery-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-selection-recovery-data/retained.csv),
[readback](../../archive/experiments/rt-live/file-selection-recovery-data/post-retirement-readback.csv),
[remaining tree](../../archive/experiments/rt-live/file-selection-recovery-data/remaining-builds.csv).
