# Forked snapshots must keep the parent's inverse and file pin intact

The cold file inverse now belongs to its capturing task. A real pre-fix
CLONE_FILES KVM boot shows two unauthorized restores of shared file bytes,
two parent pins closed by copied destructors,and two parent restores failing
EBADF: **eight failed checks**. With the fix,each final boot refuses both
foreign restores with EXDEV,leaves both parent pins and shared bytes intact,
and permits two fresh child-owned snapshot lifecycles. Parent inverses restore
both aliases without diagnostic repair.
[Before/after cases](../../archive/experiments/rt-live/file-snapshot-fork-data/snapshot-fork-cases.csv),
[summary](../../archive/experiments/rt-live/file-snapshot-fork-data/snapshot-fork-summary.csv),
[raw failed checks](../../archive/experiments/rt-live/file-snapshot-fork-data/before-failures.csv).

The [snapshot API](file_snapshot.h) records the capturing TID,checks it before
restore/recapture,and closes its pin only from the capturing task. These are
cold native-bootstrap operations;ordinary component calls gain no checks.
Capture still duplicates the actual OFD,and pread/pwrite preserve its cursor.
Use fresh objects after rebuilding. This changes private journal representation;
no live old-journal migration or ownership transfer is claimed. Keep the creator
alive in the same PID namespace. A copied pin in a private FD table is retained
until exec/exit;this avoids guessing whether a fork shared the descriptor table.
Cooperating callers serialize journal/flag operations,quiesce all aliases and
writers,and keep a completed inverse prefix stable across retries. Arbitrary
external FD mutation and process-death recovery remain outside the contract.
[Checked compatibility obligations](../../archive/experiments/rt-live/file-snapshot-fork-data/compatibility.csv).

The [regression exercise](file_snapshot_fork.h) runs in both existing process
groups under their31-export component views. Each case has its own regular
memfd,two MAP_SHARED aliases,and a CLONE_FILES child with a private journal copy.
It tests copied restore,copied destruction and a fresh child capture/restore.
The pre-fix diagnostic independently pins the same OFD,records the first lost
pin and actual EBADF,and only then repairs that exact numeric descriptor and
retries so the preceding regressions finish. Final boots never use that repair.
This extends the [code-owner fork repair](file-owner-fork-analysis.md) to the
separate file inverse;the general effect-owner guard alone did not protect a
copied snapshot used directly or destroyed by a child.

Three separate four-vCPU/2GiB KVM boots—native,observed compiled and probe-free
compiled—each pass **8,142 child+16 supervisor checks**,errors0. Each compiled
boot matches **7,912 native child+12 table/policy observations**. All78 new cold
snapshot regression checks run the actual bootstrap API in every arm and are
excluded from native-kernel equivalence credit;230 common receipts are excluded
in total. Six compiled merge negatives and four supervisor dispatch controls
remain separate. The previous24 helper/main-policy handovers,96 exit/GS
lifecycles,18 code-owner fork cases,BusyBox file workloads,real partial inverse
EFBIG/O_APPEND refusals,and lost-selection-reply recovery still pass.
[Arms](../../archive/experiments/rt-live/file-snapshot-fork-data/arms.csv),
[differential](../../archive/experiments/rt-live/file-snapshot-fork-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-snapshot-fork-data/control-scope.csv),
[handover](../../archive/experiments/rt-live/file-snapshot-fork-data/handover-receipts.csv),
[lifecycle](../../archive/experiments/rt-live/file-snapshot-fork-data/exit-receipts.csv).

Coverage stays **31 exports/group,62 bindings,41 retained graphs and23 witnessed
names**. The observed boot records3,554 actual compiled calls;410 graph checks
retain41 through pending restoration,then release41→31→0. All78 preceding
target/field/manager/observer/manifest inputs are byte-identical. Ten manager
loads remain56,389/1,000,000 processed instructions. The unchanged canonical
resident-view reader accepts31 exports,3,554 calls and410 graph checks. No
kernel,compiler,verifier/budget,KOperation,native helper or hot dispatch changes.
[Unchanged inputs](../../archive/experiments/rt-live/file-snapshot-fork-data/unchanged-execution-inputs.csv),
[per-function calls](../../archive/experiments/rt-live/file-snapshot-fork-data/per-call.csv),
[canonical reader](../../archive/experiments/rt-live/file-snapshot-fork-data/canonical-reader.csv).

The newly frozen committed WK ledger contains **3,239 distinct linked names;
this RT step adds0**. WK's cbf2037e4 reconciliation changed that ledger from the
preceding3,287;these differing metadata checkpoints are not an RT execution
regression or gain. The current scheduler/VFS/BusyBox cuts remain291/186/162
here. Candidate screening found flock/fadvise64 recorded as configured sys_ni
ENOSYS bodies,so neither is submitted or credited as real file locking/advice.
The existing sync_file_range2 offer still refuses missing_native_entry;the
other15 tail offers link. No whole-image batch or new timing study runs;cost
medians/tails remain unmeasured. The two mmap policies remain same-source
specializations,not independent stateful algorithms;generalPoCs5/6 stay
unaccepted and their closed timebox is not reopened. The earlier userspace
memcpy fault remains unresolved and is not explained by this snapshot bug.
[Headline](../../archive/experiments/rt-live/file-snapshot-fork-data/headline.csv),
[cuts](../../archive/experiments/rt-live/file-snapshot-fork-data/canonical-cuts.csv),
[candidate screen](../../archive/experiments/rt-live/file-snapshot-fork-data/arrival-screen.csv).

The oracle is the same retained L1-enabled Linux7.1.8#6 booted separately with
no targets loaded,not a new upstream-stock image. Matching native mmap flags
retain the preceding eager-policy oracle contract. Original Linux algorithms
and synchronization remain behind checked native boundaries. Header syntax
passes as a host diagnostic;the rebuilt full workload is exercised in KVM.

Raw: `results/rt-file-snapshot-fork-20261018-01/`. CRC-checked inputs/outputs and
pre-fix input ZIPs retain the source/SDK/tool closure,all four actual guest
outputs,the differing pre-fix binary/header,and replay recipes. Images and
inherited canonical triples remain at their cited retained paths. Expanded
owned build/guest duplicates retire only after this evidence is pushed.
[Archives](../../archive/experiments/rt-live/file-snapshot-fork-data/archives.csv),
[image](../../archive/experiments/rt-live/file-snapshot-fork-data/replay-image.csv),
[inherited triples](../../archive/experiments/rt-live/file-snapshot-fork-data/artifacts.csv).

After execution commit `13f3cc9d9` reached origin/main,cleanup removed **2,386
owned expanded files /39,657,472 allocated bytes summed by path** from this
scoped build and four guest outputs. This is not net filesystem reclamation.
Three ZIPs pass CRC and all14 retained archive/image/canonical-triple paths
keep identical hashes. Archive readback recovers24,426 passing final child
checks,18 snapshot-fork receipts and96 exit lifecycles,with all eight pre-fix
failed checks preserved. The canonical reader still accepts31 exports,3,554
calls and410 graph checks. One RT toolkit/input root remains289 files,
190,100,816 logical bytes/191,172,608 allocated path bytes,under3GB.
[Removed](../../archive/experiments/rt-live/file-snapshot-fork-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-snapshot-fork-data/retained.csv),
[archive readback](../../archive/experiments/rt-live/file-snapshot-fork-data/post-retirement-readback.csv),
[pre-fix readback](../../archive/experiments/rt-live/file-snapshot-fork-data/before-post-retirement-failures.csv),
[remaining tree](../../archive/experiments/rt-live/file-snapshot-fork-data/remaining-builds.csv).
