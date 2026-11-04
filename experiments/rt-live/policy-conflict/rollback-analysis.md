# Task-local trial rollback while the other SQLite client keeps running

A generic cold task-view owner now retains the previous code graph before
trying a new selection,and keeps its recovery journal after a lost reply or
failed restoration. The SQLite lookup client switches and rolls back while the
scan client continuously executes its eager version on the same kernel and
read-only database inode. Three final KVM boots pass326 observations,24
probe-free graph-lifetime checks and528 planned lookup requests. All80 common
native observations match both compiled guests. This adds local recovery to the
[accepted usefulness case](analysis.md),with zero new linked function names.
[Owner API](../task_view_trial.h), [controller](rollback.cpp),
[summary](../../../archive/experiments/rt-live/policy-conflict/rollback-data/summary.csv), [checks](../../../archive/experiments/rt-live/policy-conflict/rollback-data/checks.csv).

The calling task initializes the owner under native selection. Choosing a view
privately duplicates its incoming descriptor;the source cannot become valid
merely because allocating a backup reused a closed descriptor number. The old
view already has an owned lease. Begin moves it into the backup and arms the
trial before sending the selection request. Ordinary component calls do not
consult this owner. Finish either commits by dropping the backup or explicitly
reselects it and releases the candidate. A failed restoration retains both
leases and blocks another trial,close or commit until explicit recovery.
This API requires one private owner per task,serialized control requests,a live
manager,and no asynchronous cancellation,signal-handler writer,fork/exec or
nonlocal exit during its operations. It is native bootstrap control code,not
an automatically compiled runtime or a general effect inverse.

## Lost replies can follow a successful switch

An ordinary BPF_F_WRONLY userspace request map accepts the request update and
lets the unchanged verified manager execute the real selection. Reading the
reply then fails with EPERM. A deliberately late-journal control returns that
error and still reports no pending trial,yet a real subsequent SQLite mmap call
enters the eager compiled root rather than the old root. Both functions return
correct SQLite results,so output equality alone would miss the switched code.

The armed owner repeats the same actual failure,retains both descriptors and
marks recovery pending. Commit refuses EOWNERDEAD because a failed reply cannot
establish the selection. An explicit retry through a usable manager restores
the old root. Tracing observes one eager/zero old-root calls in each lost-reply
probe,including the deliberately unsafe control. No bytecode rewrite,custom
verifier or simulated selection is used. The write-only-map manager loads under
the existing verifier with map flag16. The initial protocol's successful boots
are diagnostic only;they did not cover lost replies and retain their exact
older source/binary separately.
[Control observations](../../../archive/experiments/rt-live/policy-conflict/rollback-data/checks.csv),
[actual manager loads](../../../archive/experiments/rt-live/policy-conflict/rollback-data/write-only-manager.csv),
[replay archives](../../../archive/experiments/rt-live/policy-conflict/rollback-data/archives.csv).

The second real failure occurs during rollback:a separately loaded manager's
private request map is frozen. Its update refuses EPERM before dispatch. The
owner retains the candidate and backup,blocks nested trial/close and refuses
commit after this uncertain restoration. SQLite continues through the eager
root. A healthy manager then restores the old root. These failures are scoped
to the lookup task's control channels;the scan task's manager and selection
remain usable. Begin/rollback failure does not mean that no effect happened;
both versions must satisfy their compatibility obligations during uncertainty.

## Live execution and code leases

| Final guest | Common/control checks | Peer scan requests | Graph checks |
|---|---:|---:|---:|
| Separate native-only |80|23|0|
| Compiled with tracing |125|45|0|
| Compiled without probes |121|44|24|

Every guest runs11 phases,each with16 lookup connection/query/close requests.
The peer performs full-table scans continuously until explicit shutdown and
completes a fresh request fully contained within every phase. Each compiled
guest records peer application intervals overlapping all six required
selection/rollback actions. The lookup and scan processes have distinct process
groups and remain pinned to guest CPUs2 and1. This is observed interval overlap
and progress at native control boundaries,not proof that arbitrary suspended
compiled kernel stacks can switch.
[Phase receipts](../../../archive/experiments/rt-live/policy-conflict/rollback-data/phases.csv), [peer jobs](../../../archive/experiments/rt-live/policy-conflict/rollback-data/peer-jobs.csv),
[overlap](../../../archive/experiments/rt-live/policy-conflict/rollback-data/switch-overlap.csv), [groups](../../../archive/experiments/rt-live/policy-conflict/rollback-data/groups.csv).

The traced guest observes128 planned lookup mmap calls through the expected
compiled root,zero through the other root,and zero compiled calls in native
phases. Two additional eager calls prove the lost-reply cases. The peer makes
45 eager calls and zero old-root calls,matching its45 request records. Thus175
actual compiled entry calls are observed;native-mode request counts are not
promoted to compiled execution. Tracing is excluded from the lease-only guest.
[Routing](../../../archive/experiments/rt-live/policy-conflict/rollback-data/routing.csv), [lost-reply counters](../../../archive/experiments/rt-live/policy-conflict/rollback-data/checks.csv).

Both clients retain a SQLite connection and a real file-mapping alias across
all phases. Exact query values,shared inode/read-only mode,header bytes and
protection split/restore checks pass. The lookup retries rollback,tries native
and rolls back again,then commits the eager version and restores native.
File SHA256 stays identical before/after every guest. These checks preserve
read-only file contents and permissions;population/residency effects are not
undone by restoring code.

In the probe-free guest,all original-view producers close before the eager
trial. The old root stays alive while the subject selects eager and only its
saved descriptor retains that graph. The native trial also retains the old
root through the backup. Commit finally retires the old program with ENOENT
while the eager peer keeps scanning. After the subject exits,the eager graph
still belongs to the peer;after peer shutdown it retires too. All four loaded
root instances across the two final compiled guests retire. A failed lookup
other than ENOENT is not counted as retirement.
[Lease observations](../../../archive/experiments/rt-live/policy-conflict/rollback-data/leases.csv), [final retirement](../../../archive/experiments/rt-live/policy-conflict/rollback-data/released.csv),
[real root admissions](../../../archive/experiments/rt-live/policy-conflict/rollback-data/admissions.csv).

## Obligations and measurement limits

Representation and field declarations are unchanged. The two pure policies
still invoke Linux's original mapping/fault operations and rely on its existing
locks,reference counts and lifetime rules. No callback,pointer,ownership or
lock state is added by the policy. The owner retains code leases;self-selection
occurs between synchronous mmap calls through the existing native bpf control
entry. A retained read-only alias/connection exercises shared inode/page-cache
state,but does not establish compatibility of two new stateful allocators,
worker/IRQ propagation,layout migration or cancellation of this cold owner.
No automatic compatibility inference or full state/effect rollback follows.
General PoCs5/6 remain unaccepted.

Native runs separately with the same L1-enabled Linux7.1.8 image and original
native mmap,with no component views loaded. This is not a separately built
stock-kernel comparison. The unmodified SQLite3.45.1 library,67,268,608-byte
immutable database,both compiled roots,fields,manager and observer files are
hash-identical to the usefulness confirmation. The write-only manager changes
only its ordinary userspace map-access flag at load. Clang/LLVM18.1.3 builds
the new native controller;C and C++ header clients pass with the recorded SDK
includes. The first bare syntax diagnostic omitted those include paths and
failed to locate bpf/bpf.h;the corrected recorded clients are the claimed checks.
[Unchanged inputs](../../../archive/experiments/rt-live/policy-conflict/rollback-data/unchanged-inputs.csv),
[actual images](../../../archive/experiments/rt-live/policy-conflict/rollback-data/images.csv), [client checks](../../../archive/experiments/rt-live/policy-conflict/rollback-data/client-syntax.csv).

No kernel,verifier,JIT,budget,KOperation or compiled function change occurs.
The existing task-table load/indirect dispatch remains;this cold helper adds no
framework instruction to ordinary calls. No new per-call cost distribution or
application speedup is measured here. The earlier5.58%/6.35% usefulness result
remains separately scoped. The demonstration gains a verified local trial/
recovery protocol;linked-name gain is0. The named whole-image union readback is
[retained with its source commit](../../../archive/experiments/rt-live/policy-conflict/rollback-data/linked-headline.csv),not one
jointly resident set or coverage attributed to this change.

Raw:results/rt-policy-rollback-20261017-01/. Primary boots are kvm/native-final,
kvm/observed-final and kvm/lease-final. Earlier native/observed boots use the
initial protocol and get no final-acceptance credit. inputs.zip and outputs.zip
retain the exact final source,executable,database,libraries,objects,recipes and
observations;initial-protocol.zip retains the older setup. All three archives
pass CRC and SHA256 readback. Completed expanded build/raw duplicates retire
after this analysis and extracts are pushed. At most two reusable RT build
roots remain;no whole-image compiler/admission batch ran.


Afterca6c3bbe4 was pushed,the complete policy-rollback build subtree and expanded
KVM raw tree were retired:244 files,121,671,680 allocated bytes. The inventory
was persisted before deletion and after each completed removal. No active reader
was found. All10 retained archive/base-input/execution-image paths remain
hash-identical,and all four retained ZIPs pass CRC readback.
[Retirement inventory](../../../archive/experiments/rt-live/policy-conflict/rollback-data/retirement.csv).
Expanded raw/build citations are historical;exact source,binaries and receipts
remain in the archives. The reusable RT roots are704MiB and107MiB,below3GiB each.
