# Arm the inverse before interrupting a sleeping apply

The generic process-view owner now has an opt-in interruptible effect update.
Two accepted native/compiled KVM boots pass **96 real aliased-graph scenarios**:
32 cancellations inside a blocked apply,32 explicit thread exits,and32 legacy
controls whose cancellation stays disabled until the read is released. All
preserve the exact `AuvBC` stream and restore coherent object construction.
The32 interruptible cancellations complete without releasing their read gate.
[Cases](../../archive/experiments/pp-process-versions/interruptible-data/cases.csv), [joins](../../archive/experiments/pp-process-versions/interruptible-data/joins.csv),
[outcomes](../../archive/experiments/pp-process-versions/interruptible-data/outcomes.csv).

## Journal before cancellation

[The shared owner](../rt-live/function_view_update.h) adds prepared/direct
`rt_function_view_update_effects_interruptible` APIs. Preparation and publication
retain the existing disabled-cancellation contract. Before calling apply,the
owner closes the temporary incoming descriptor and records the inverse,argument,
old-view backup and descriptor flags. Apply then uses deferred cancellation when
its caller enabled cancellation. A caller that already disabled cancellation
keeps it disabled. Its original cancellation type is restored on completion.

If apply is cancelled or calls pthread_exit,a cleanup handler delivers
−1/ECANCELED and unlocks the owner. It leaves the complete journal to a surviving
caller rather than running a potentially sleeping/refusing inverse on the dying
thread. Constructors/updates refuse with EOWNERDEAD until recovery. A normal
return disables cancellation again and follows the original success/failure
path:success commits and releases the backup;failure runs its inverse before
selector restoration. Existing return-only/delivered APIs keep apply
uninterruptible. Owner layout stays **88 bytes**,selected offset40,result8.
[Layout](../../archive/experiments/pp-process-versions/interruptible-data/owner-layout.csv),
[legacy clients](../../archive/experiments/pp-process-versions/interruptible-data/client-compatibility.csv).

This is an explicit callback contract,not automatic stack repair. Apply must be
safe at its deferred cancellation points and must not change cancellation mode,
throw or longjmp. Preparation and inverse remain non-exiting and cancellation
disabled. The surviving caller owns result storage,inverse arguments,object
membership and code/storage leases. The runtime discovers none of these and
provides no process-death recovery or arbitrary compiled-frame cancellation.

## Interrupted effects and shared aliases

Each accepted guest runs two unprivileged process groups with opposite
file-owned split/remap policies. Both selection phases,FD_CLOEXEC values and
incoming deferred/asynchronous cancellation types run all three routes. Each
apply constructs a candidate object,maps two aliases and performs the generated
16→24-byte **owned work-record** migration. A sleeping fork descendant consumes
`A`,appends `uv`,and acknowledges it;apply accepts `BC`,then blocks in a second
pipe read. The controller checks that actual thread's read syscall and fd.

| Route | Thread completion | Journal on handoff |
|---|---|---|
| Existing disabled apply | Cancellation waits for manual read release;normal failure attempts inverse | EINVAL,cursor1,old view and inverse retained |
| Interruptible apply cancellation | PTHREAD_CANCELED without releasing read | ECANCELED,cursor0,no inverse attempted |
| Interruptible explicit exit | pthread_exit(0x1234),after releasing read | ECANCELED,cursor0,no inverse attempted |

Cleanup reacquires the owner. Every handoff retains the original argument,
callback and close-on-exec backup. Existing object methods continue working.
All192 attempted constructor/update acquisitions refuse while recovery is
pending. Recovery first refuses an unaligned second-alias unmap with EINVAL,
then the generated reverse-migration domain with ERANGE. After those repairs,
the inverse completes but a real RLIMIT_NOFILE change makes dup3 restoration
fail with EBADF. Only the selector backup then remains. Repairing that limit
finishes restoration;an idle retry invokes no inverse. Fresh objects capture
both restored methods,descriptor flags/counts match,and the descendant receives
exactly `AuvBC` through EOF:480 bytes across96 scenarios.

These are real duplicated descriptors,shared mappings and sleeping descendants;
the migrated progress records are diagnostic owned records,not Linux VMA/file
layouts. The inverse retires provisional aliases and projects recorded progress;
it neither erases the peer's committed output nor replays apply.
[Objects](../../archive/experiments/pp-process-versions/interruptible-data/objects.csv), [methods](../../archive/experiments/pp-process-versions/interruptible-data/methods.csv),
[explicit obligations](../../archive/experiments/pp-process-versions/interruptible-data/compatibility.csv).
Normal-return controls also cover NULL inverse/storage,prepare refusal,EIO
apply failure,two successful returns,original cancellation type and a disabled
caller. [Controls](../../archive/experiments/pp-process-versions/interruptible-data/controls.csv).

## A real asynchronous completion failure found during this step

Three native diagnostic boots failed before the compiled arm ran. The first
stopped at an asynchronous legacy control's join assertion. The second recorded
that a cancelled thread joined with4660,the preceding explicit exit value,
instead of PTHREAD_CANCELED. A third removed the cancellation-type inspection
from the cleanup stimulus and still reproduced both groups' stale4660 results.
Those failures are retained and earn no accepted-scenario credit.
[All five boots](../../archive/experiments/pp-process-versions/interruptible-data/guest-attempts.csv).

Inspection of the **actually executed static worker** shows its linked
`__pthread_setcancelstate` pending-asynchronous path entering unwind without
writing the thread result. `__pthread_setcanceltype` instead writes−1 at TLS
0x628 before unwind. The stale value matching the preceding exit is consistent
with reused thread storage;this experiment does not inspect libc's allocator.
[Exact instruction observations](../../archive/experiments/pp-process-versions/interruptible-data/libc-inspection.csv).

One common cold restoration helper now switches to deferred mode,restores the
previous cancellation state,then restores the original type. A pending
asynchronous cancellation therefore uses the type-transition path. No libc
private field is written and no version whitelist is added. The same helper
covers constructor/update/recovery unlocks and owner-lock failure restoration.
Both accepted boots keep the strict thread-result assertions. All48 joins per
accepted guest have the expected −1 cancellation or4660 explicit-exit result;
no stale exit result remains in a cancellation receipt. This adds cold pthread
calls and makes no ordinary component-call change.

## Regression and execution scope

All previous recovery/update/constructor/effect cases pass again. Their strict
reader receives a temporary view excluding only `factory-interrupt-*` records;
the new reader checks that family separately against untouched raw observations.
The retained27 tables keep their earlier992 split/960 remap scope;actual full
logs now contain **1,184 split/1,152 remap checks per accepted guest**,all passing
and native/compiled-equal. Four BPF executable sections are byte-identical to
the preceding recovery-delivery run. Five existing C/C++ clients compile.
**Zero new timing samples**;total binding overhead remains unisolated.
[Retained scope](../../archive/experiments/pp-process-versions/interruptible-data/retained-scope.csv),
[policy code](../../archive/experiments/pp-process-versions/interruptible-data/policy-code.csv).

The compiled accepted arm checks,links and restores the historical **272-original
/230-scheduler** PP cohort with2,062 matching entry-byte checks,zero controller
errors and complete BusyBox bodies equal to separately booted native Linux.
All816 object/authority/final-IR inputs equal the retained bundle. All boots use
the retained actual Linux7.1.8 #6 PP image;accepted guests have4 vCPUs/2GiB,TSC
read back. LLVM18.1.3 BPF,GCC13.3.0 native stimulus,existing L1 extensions and
inherited2,048-subprogram/1,000,000-instruction limits remain. No kernel,verifier,
JIT,budget or KOperation change.
[Runtime](../../archive/experiments/pp-process-versions/interruptible-data/shared-runtime.csv),
[image identities](../../archive/experiments/pp-process-versions/interruptible-data/images.csv),
[retained inputs](../../archive/experiments/pp-process-versions/interruptible-data/retained-artifacts.csv).

**Whole image linked in place remains2,334 together,kernel/sched268,canonical
BusyBox144/1,012.** An independently pulled bounded cut of eight fresh completed
offers emits zero live-entry objects:four register-ABI refusals (six to ten
native arguments)and four absent entry trace sites. Prior PP exclusions now
run before selection;no old PP entries are reoffered. No zero-gain global
runtime replay or whole-image compiler/admission batch runs.
[Arrival failures](../../archive/experiments/pp-process-versions/interruptible-data/arrival-preparation.csv).

This advances PoC5 through a sleeping interrupted native apply with joint
state/effect recovery. The owner and callbacks are native bootstrap C;
automatic shared-state invariant inference,two stateful scheduler algorithms,
kernel worker/IRQ propagation,arbitrary sleeping compiled frames,agent evolution
and the fully compiled runtime remain open. This is not general PoC6 compatibility.

Raw:`results/rt-pp-interruptible-20261017-01/{checked,join-diagnostic,final,validated}/`.
The historical name `final` is a failed diagnostic;only `validated` is credited.
[Exact archives](../../archive/experiments/pp-process-versions/interruptible-data/archives.csv) retain all five boots,all four
frozen source/build variants,the executed libc disassembly,generated migration
code,commands and bounded arrival inputs/failures. Both ZIPs pass full CRC;
the shared835-member PP input bundle remains a dependency. Owned completed
raw/build paths retire only after this analysis and CSVs push. Two RT roots
remain below3GiB.

After `64a15a65b` was pushed, [retirement](../../archive/experiments/pp-process-versions/interruptible-data/retirement.csv) removed 7,527 completed files/854,196,224 allocated bytes across eight owned build/raw/preparation paths. The inventory was persisted before deletion and each completion retained. Raw directory citations above are historical. All 7,005 canonical cohort/repair object-authority-final-IR references, both manifests, runtime quarantine, both image pairs, the shared PP input bundle and preceding PP/shared-memory archives remain hash-identical. Compact observations reproduce 33 interruption and retained regression CSVs byte-for-byte, preserving earlier subset scopes. Both exact new archives pass CRC and SHA256. [Readback](../../archive/experiments/pp-process-versions/interruptible-data/retirement-checks.csv). No live reader or foreign path was removed; two reusable RT roots remain below3GiB.
