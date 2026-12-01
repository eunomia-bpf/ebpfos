# Closing a task view needs the recovery journal too

`rt_task_view_owner_close` now restores native selection through the existing
trial protocol. A failed reply keeps the owner initialized, the previous code
lease and a pending journal. Commit and another close refuse until an explicit
rollback recovers the saved selection; a confirmed close releases the old lease
and uninitializes the owner. This fixes a gap in the [previous trial
owner](rollback-analysis.md), whose close dispatched before arming recovery.
The owner representation and compiled call path are unchanged.
[API](../task_view_trial.h), [live controller](rollback.cpp).

The same new regression run with the preceding pushed header has **12 failing
subject checks**, application exit 1 and two parent summary errors. After the
actual old close returns EPERM from a lost reply, it reports initialized and
idle despite the task selecting native. A retry closes the owner rather than
refusing a pending recovery; rollback then returns EINVAL. The phase 8 planned
requests record zero eager calls instead of 16. The only changed source in the
old/new controller closures is `task_view_trial.h`; both use the same compiler,
Linux image, database, libraries, manager and compiled roots. This is an actual
old-header KVM regression, separate from the deliberately unjournaled control
also retained in the final controller.
[Regression](../../../archive/experiments/rt-live/policy-conflict/close-data/regression.csv), [prior failing rows](../../../archive/experiments/rt-live/policy-conflict/close-data/prior-failures.csv).

The post-dispatch error uses an ordinary BPF_F_WRONLY userspace request map.
The unchanged verified manager executes native selection, then userspace reply
lookup fails EPERM. The fixed close retains its old descriptor and marks
recovery pending before dispatch. Commit refuses EOWNERDEAD and another close
refuses EBUSY. Recovery through the previously frozen private manager refuses
EPERM and keeps that journal and lease. A healthy manager restores eager
selection; a subsequent healthy close and reinitialization both succeed.
No simulated selection, injected bytecode, verifier change or new kernel
mechanism is used. [Checks](../../../archive/experiments/rt-live/policy-conflict/close-data/checks.csv),
[real manager loads](../../../archive/experiments/rt-live/policy-conflict/close-data/write-only-manager.csv).

Three final KVM boots pass **384 checks**, including 80 common observations
identical to the separate native oracle, and 24 probe-free graph-lifetime
checks. Both compiled guests record all seven required control/peer overlaps
(14 total). The lookup task performs 176 planned requests per boot while a
separate process group keeps scanning the same immutable SQLite database and
sharing its inode/page cache. The scan completes 23 native,40 traced and 43
probe-free requests, with fresh progress fully contained in every phase.
Retained SQLite connections and file aliases remain valid through selection,
failed recovery, protection split/restore and cleanup. Database SHA256 stays
unchanged in all four boots, including the failing old-header regression.
[Summary](../../../archive/experiments/rt-live/policy-conflict/close-data/summary.csv), [phases](../../../archive/experiments/rt-live/policy-conflict/close-data/phases.csv),
[groups](../../../archive/experiments/rt-live/policy-conflict/close-data/groups.csv), [peer jobs](../../../archive/experiments/rt-live/policy-conflict/close-data/peer-jobs.csv),
[overlap](../../../archive/experiments/rt-live/policy-conflict/close-data/switch-overlap.csv).

In the traced final guest, all 128 planned compiled lookup calls reach only the
expected root. The two earlier lost-begin-reply probes make two eager calls.
The four close probes record eager counts 0,0,0,1 and no old-root calls: the
unjournaled close, pending fixed close and refused recovery all leave native
selected, while healthy recovery restores eager. The scan peer makes 40 eager
calls and zero old-root calls. Thus 171 compiled entry calls are observed; the
three native close probes receive no compiled-execution credit. Observer
attachments are absent from the lease guest. Its 24 checks retain the prior
backup-only old-graph survival and retirement on commit while the peer remains;
all four loaded root instances across the two final compiled boots eventually
retire. Close itself retains the descriptor, but its eager graph is also held
by the peer, so this is not an exclusive-backup graph-lifetime proof for close.
[Routing](../../../archive/experiments/rt-live/policy-conflict/close-data/routing.csv), [leases](../../../archive/experiments/rt-live/policy-conflict/close-data/leases.csv),
[final release](../../../archive/experiments/rt-live/policy-conflict/close-data/released.csv), [admissions](../../../archive/experiments/rt-live/policy-conflict/close-data/admissions.csv).

This is a generic cold native-bootstrap control fix for all task-view owners;
ordinary calls never read the owner. Both compiled policy objects, declarations,
manager, observer, SQLite 3.45.1 library and database are unchanged from the
usefulness confirmation. C and C++ public-header clients pass with the retained
SDK includes; Clang/LLVM18.1.3 builds the native controller. Native runs as a
separate boot of the same L1-enabled Linux 7.1.8 image with original mmap and no
views loaded, rather than a separately built stock kernel. Actual image hashes
and versions are retained. No new timing study, hot instruction, layout,
compiler rule, kernel, verifier, JIT, budget or KOperation change occurs.
[Unchanged inputs](../../../archive/experiments/rt-live/policy-conflict/close-data/unchanged-inputs.csv),
[header clients](../../../archive/experiments/rt-live/policy-conflict/close-data/client-syntax.csv), [images](../../../archive/experiments/rt-live/policy-conflict/close-data/images.csv).

The source contract still requires a private owner per task, serialized control,
a live manager and no cancellation, signal-handler writers, fork/exec or
nonlocal exit during its operations. Restoring code does not undo page
population or application effects. Native Linux supplies the common layout,
locks and lifetime discipline for both pure mapping policies; arbitrary shared
stateful algorithms, workers/IRQ and automatic semantic compatibility are not
established. Existing task-table load/indirect dispatch remains; total per-call
cost is unisolated. Earlier usefulness gains 5.58%/6.35% retain their separate
scope. General PoCs #5/#6 remain unaccepted and their closed timebox is unchanged.
This fix adds zero linked names; the [frozen headline readback](../../../archive/experiments/rt-live/policy-conflict/close-data/linked-headline.csv)
is not one jointly resident image. No whole-image batch ran and no workstream was
awaited.

The initial invocation failed before KVM because reconstruction omitted the
Python guest helper; restoring that unchanged closure from the pushed replay
fixed launch. It receives no execution credit. The first collector also inherited
the preceding rollback-data destination; its report refused missing close-data.
The 16 unpublished prior CSV changes were restored from the committed baseline,
and the corrected reader reproduced the new directory from unchanged raw. No
KVM rerun or result reclassification followed that destination repair. Raw:
`results/rt-policy-close-20261017-01/`, final boots at
`kvm/{native-final,observed-final,lease-final}` and failing diagnostic `kvm/pre-fix`.
[Replay archives](../../../archive/experiments/rt-live/policy-conflict/close-data/archives.csv) retain exact source closures,
controllers, inputs, commands and all observations. Expanded owned raw/build
files retire after this evidence is pushed; two reusable RT roots remain.

After `d78071ae1` was pushed,[retirement](../../../archive/experiments/rt-live/policy-conflict/close-data/retirement.csv) removed 246 completed raw/build files and 122,068,992 allocated bytes. Inventory and retained hashes were persisted before deletion and after each removal. No active reader or foreign path was removed. All12 retained paths remain SHA256-identical,including four canonical component artifacts,two image files and six CRC-checked replay archives. [Readback checks](../../../archive/experiments/rt-live/policy-conflict/close-data/retirement-checks.csv). Raw directory citations above are now historical;the complete policy-close subtree is gone and two reusable RT roots remain below3GiB.
