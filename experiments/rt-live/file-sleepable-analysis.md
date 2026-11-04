# Recover five sleepable syscall entries in the per-process component

**Whole-image linked-name union3,092→3,097 (+5)** against the frozen committed
canonical ledger. Five bodies previously refused by the global-entry loader
now bind through the existing sleepable syscall-component context:
`getcpu`, `getgroups`, `getresgid`, `getresuid`, and `rt_sigsuspend`.
All five run at their real entries. Each process group grows **21→26 exports**,
with36 retained target graphs; witnessed names grow13→18. This is a scoped
arrival batch, not a whole-image run or3,097 jointly active functions.
[New names and prior class](../../archive/experiments/rt-live/file-sleepable-data/arrivals.csv),
[headline attribution](../../archive/experiments/rt-live/file-sleepable-data/headline.csv),
[canonical cuts](../../archive/experiments/rt-live/file-sleepable-data/canonical-cuts.csv).

The saved batch-01 failures share the same actual reason: a sleepable global
function called in a non-sleepable program. Their source bodies need no
compiler rewrite. The existing generic task-view loader loads them as
sleepable syscall components, resolves their original BTF prototypes and
constructs the immutable syscall tables. No per-function routing adapter,
syscall ordinal, native helper, KOperation, verifier/budget change or kernel
change is introduced. Both views publish every eligible arrival before the
tasks select them. The eleven candidate singleton views include the previous
`sync_file_range2` refusal: its native FUNC exists, but x86 has no syscall-table
entry, so it still refuses−ENOENT while all ten neighbors bind.
[Every candidate](../../archive/experiments/rt-live/file-sleepable-data/compiled-candidate-admission.csv),
[intake](../../archive/experiments/rt-live/file-sleepable-data/compiled-component-intake.csv),
[classes](../../archive/experiments/rt-live/file-sleepable-data/intake-classes.csv),
[52 actual bindings](../../archive/experiments/rt-live/file-sleepable-data/compiled-bindings.csv).

The observed boot records **2,642 compiled calls**, including950 to these five
arrivals: getcpu256, getgroups258, getresgid130, getresuid130 and
rt_sigsuspend176. The workers check credential/group outputs, pinned CPU/node
outputs, optional pointers and actual invalid-pointer/size refusals. The
supervisor observes both workers blocked inside compiled `rt_sigsuspend` before
sending SIGUSR1. Its native arm observes the original native syscall instead.
Both signal masks restore, and the peer continues on its own mmap policy.
BusyBox still completes eight file-work rounds per group and its recorded
fallocate/sync applet PIDs supply48 previously covered entry calls. Additional
non-worker arrival calls are counted, without attributing them to a particular
applet without a PID receipt. [Per-function observations](../../archive/experiments/rt-live/file-sleepable-data/per-call.csv),
[worker checks](../../archive/experiments/rt-live/file-sleepable-data/compiled-arrivals.csv),
[blocked stacks](../../archive/experiments/rt-live/file-sleepable-data/compiled-sigsuspend.csv),
[BusyBox receipts](../../archive/experiments/rt-live/file-sleepable-data/busybox-entry-calls.csv).

Three final separate four-CPU/2GiB KVM boots—native, observed compiled and
probe-free compiled—each pass **6,678 child and16 supervisor checks**, errors0.
Each compiled boot matches6,650 native child observations and12 table/policy
observations;28 common controller receipts are excluded from equivalence
credit. Six compiled-only merge negatives and four supervisor dispatch
controls remain separate. Ten unchanged manager loads report56,389 processed
instructions under the same1,000,000 limit. All existing EFBIG/O_APPEND,
aliased-byte/length inverse, descriptor reuse, fork-journal refusal and lost
selection-reply checks still pass. Both compiled boots retain36 graphs through
the two pending recovery states, then release **36→26→0**;360 lease observations
pass. [Arms](../../archive/experiments/rt-live/file-sleepable-data/arms.csv),
[differential](../../archive/experiments/rt-live/file-sleepable-data/differential.csv),
[manager verification](../../archive/experiments/rt-live/file-sleepable-data/manager-verifier.csv),
[graph lifetime](../../archive/experiments/rt-live/file-sleepable-data/compiled-lifetime-counts.csv).

The first workload wrongly armed an unavailable timer and entered sigsuspend
regardless of the result. The retained image has `CONFIG_POSIX_TIMERS=n`.
Two initial guests timed out; a progress diagnostic was stopped after locating
the stall. These three incomplete attempts receive zero execution credit and
retain their exact controller/source, commands and serial streams. Corrected
native precondition calls in two final guests return−1/ENOSYS. The final
workload requires no timer: it blocks SIGUSR1 before publishing readiness,
atomically unblocks it through sigsuspend, and the supervisor sends the signal
only after observing that actual blocked syscall. Kernel configuration stays
unchanged. [Failed attempts](../../archive/experiments/rt-live/file-sleepable-data/failed-attempts.csv),
[actual timer refusal](../../archive/experiments/rt-live/file-sleepable-data/timer-precondition.csv).

All32 preceding target objects, their23 field files, manager and observer
remain byte-identical:57 execution inputs. Only five target objects/field files
and the manifest are added/changed. The new IR and declared fields rebase
through the existing LLVM/BTF tools from the retained canonical runtime358
image to the unchanged execution image. No source effect declaration is
invented. Static root disassembly has50–131 JIT instructions versus24–42
native instructions; it excludes callee execution and is not a latency result.
No new timing study runs; every median/tail stays unmeasured. Normalized
admission/per-call tables contain the36 accepted graphs; the separate37-row
candidate table retains the refusal. The existing canonical resident-component
reader accepts all26 exports,2,642 hits and360 lease observations without a
reader or safety-check change. [Unchanged inputs](../../archive/experiments/rt-live/file-sleepable-data/unchanged-execution-inputs.csv),
[new inputs](../../archive/experiments/rt-live/file-sleepable-data/new-execution-inputs.csv),
[disassembly](../../archive/experiments/rt-live/file-sleepable-data/instructions.csv),
[canonical readback](../../archive/experiments/rt-live/file-sleepable-data/canonical-reader.csv).

The native oracle boots the same retained L1-enabled **Linux7.1.8#6** image
separately with no targets loaded, not a newly built upstream-stock kernel.
Layouts and original native allocator/file/signal/credential ownership and
locking remain unchanged. Caller barriers quiesce all affected file aliases
for inverse attempts; task-private journals and immutable views retain
lifetimes. The new credential/group/CPU exports use existing Linux state and
checked native boundaries. There is no general shared-state compatibility
proof, worker/IRQ propagation, arbitrary kernel-layout migration, metadata/
sparse/PTE undo or process-death recovery. The two mmap policies still share
native allocator/file logic; this step does not establish independent stateful
replacement algorithms or accept general PoCs5/6. Their closed timebox and the
prior usefulness experiment's scope remain. [Image identity](../../archive/experiments/rt-live/file-sleepable-data/replay-image.csv),
[actual versions](../../archive/experiments/rt-live/file-sleepable-data/versions.csv).

Raw: `results/rt-file-sleepable-20261018-01/`. CRC-checked `inputs.zip` retains
exact final source/binaries,37 targets,fields,manager,SDK,compiler tools,
source IR and configured image receipt; `outputs.zip` retains actual final and
incomplete guest output,disassembly and setup receipts. `timer-control/inputs.zip`
retains the failed workload. The unchanged execution image remains at
`results/rt-file-growth-20261018-01/execution-image/`; five current-image
component/field triples also remain under this run's `artifacts/` with their
sleepable context. Expanded build/raw duplicates retire after evidence push.
[Archives](../../archive/experiments/rt-live/file-sleepable-data/archives.csv),
[accepted triples](../../archive/experiments/rt-live/file-sleepable-data/artifacts.csv).

The component retains explicit representation,synchronization/lock-order,
ownership/lifetime,callback,in-flight and migration/rollback obligations.
Their checked scope and remaining algorithm-compatibility limit are in
[compatibility.csv](../../archive/experiments/rt-live/file-sleepable-data/compatibility.csv).

After execution commit `9a86ab25b` was pushed, cleanup removed **2,287 owned
files /99,098,624 allocated bytes summed by path** from the scoped build and
expanded final/incomplete guest outputs and disassembly. This is not net
filesystem reclamation. Three ZIPs pass CRC;all20 retained archive,image and
canonical-triple paths keep identical hashes. Archive readback recovers all
20,034 passing final child checks. One RT input/toolkit root remains289 files,
190,100,816 logical bytes/191,172,608 allocated path bytes,under3GB.
[Removed](../../archive/experiments/rt-live/file-sleepable-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-sleepable-data/retained.csv),
[readback](../../archive/experiments/rt-live/file-sleepable-data/post-retirement-readback.csv),
[remaining tree](../../archive/experiments/rt-live/file-sleepable-data/remaining-builds.csv).
