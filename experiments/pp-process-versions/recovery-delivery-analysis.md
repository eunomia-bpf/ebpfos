# Recovery completion survives the recovering thread

The generic cold process-view owner now offers
`rt_function_view_recover_delivered`. Two separate native/compiled KVM boots
pass **320 cancelled recovery attempts**, preserving **160 persistent results**:
96 errors,32 successful selector restorations and32 idle no-ops. The160
return-only controls leave the caller's sink unchanged,as their existing API
contract permits. All64 complete scenarios preserve the consumer's exact
`AuvBC` history and finish with descriptor balance.
[Attempts](../../archive/experiments/pp-process-versions/recovery-delivery-data/attempts.csv),
[cases](../../archive/experiments/pp-process-versions/recovery-delivery-data/cases.csv),
[outcomes](../../archive/experiments/pp-process-versions/recovery-delivery-data/outcomes.csv).

## One completion rule through inverse and selector recovery

[The shared owner](../rt-live/function_view_update.h) writes recovery's value
and errno into caller-owned storage while holding its existing mutex,before
cancellation resumes. This reuses constructor/update result storage and adds
no owner field. Successful results carry error0 even when errno was nonzero
on entry. NULL storage refuses before recovery;failure to acquire the owner
leaves storage unchanged. The old return-only API calls the same implementation
without delivery and retains its original handoff obligation.

The result describes this attempt. Existing recovery fields still identify
unfinished work:after a successful inverse but a refused selector restore,the
callback/argument are cleared and only the old-view descriptor remains pinned.
A successful retry closes that descriptor;an idle retry calls no inverse.
Delivery discovers no leases,frees no context and makes no I/O transactional.
The surviving caller retains the sink and all object/code/argument leases while
needed,serializes their use,and decides when to release them.

Each guest has two unprivileged process groups with opposite file-owned
split/remap policies. Each group runs both selection phases,both FD_CLOEXEC
states,both deferred/asynchronous cancellation,and delivered/return-only
controls. Each of32 scenarios executes five cancelled recovery attempts:

| Attempt | Actual recovery work | Delivered value/errno | State retained |
|---|---|---|---|
| 1 | Misaligned second alias cleanup refuses | −1/EINVAL | Layout2,cursor1,inverse and old-view descriptor |
| 2 | Alias cleanup completes;generated reverse migration refuses reserved field | −1/ERANGE | Layout2,cursor2,inverse and old-view descriptor |
| 3 | Reverse migration completes;RLIMIT_NOFILE makes dup3 restoration fail | −1/EBADF | Layout1,cursor2,old-view descriptor only |
| 4 | Descriptor limit repaired;selector restoration completes | 0/0 | No pending callback,argument or descriptor |
| 5 | Idle recovery | 0/0 | No inverse replay or new journal |

For the first three attempts,cancellation is queued while the inverse holds
the owner. For selector-only and idle recovery,the main thread holds the owner,
checks the recovering thread's actual `/proc/self/task/<tid>/syscall` futex wait,
queues cancellation and releases the mutex. There is no recovery API test hook.
Cleanup reacquires the owner and checks both the delivered result and every
pending-state transition. In these runs,the surviving caller keeps borrowed
state alive until the retained inverse completes. These are finite observed schedules,
not a proof of arbitrary interleavings.

A forked consumer sleeps during recovery. It has already consumed `A` and
appended `uv`;the update has accepted `BC`. Recovery neither replays that prefix
nor erases the peer's observations. All320 bytes across64 scenarios equal
`AuvBC`. The16→24-byte generated migration acts on **owned diagnostic work
records**,aliased through duplicated real policy-file descriptors and shared
mappings;it does not change Linux VMA/file layouts. Complete fixture membership
and source-specific inverse callbacks remain supplied.
[Compatibility obligations](../../archive/experiments/pp-process-versions/recovery-delivery-data/compatibility.csv).

Existing objects execute both methods during every pending/completed state;
fresh construction after recovery obtains the restored version. All method
results and actual program IDs match their expected generation and the separate
native oracle. Each guest adds384 split and384 remap checks,totaling
**992 split/960 remap checks per guest**. Callback/program graphs disappear at
the retained final release checks;no physical code-page reclamation timing is
inferred. [Methods](../../archive/experiments/pp-process-versions/recovery-delivery-data/methods.csv),
[objects](../../archive/experiments/pp-process-versions/recovery-delivery-data/objects.csv).

## Regression,code and actual execution identity

The owner stays88 bytes,selected offset40,result storage8. Five C/C++ clients
compile. Four BPF policy executable sections are byte-identical to the preceding
update-delivery run;**zero new timing samples** are taken. This changes cold
native bootstrap completion only. Ordinary methods gain no lock,lookup or
selector instruction;total binding overhead remains unisolated here.
[Layout](../../archive/experiments/pp-process-versions/recovery-delivery-data/owner-layout.csv),
[clients](../../archive/experiments/pp-process-versions/recovery-delivery-data/client-compatibility.csv),
[policy code](../../archive/experiments/pp-process-versions/recovery-delivery-data/policy-code.csv).

All preceding constructor,update-delivery,selector,effect and inverse-cancel
cases pass again. The old effect reader's broad `factory-recovery-*` predicate
mistakenly counts the new method tags as historical checks,raising its old
352/352 count to736/736. It now enumerates its original receipt families.
The update reader accepts a requested stage and derives its summary from the
rows present. All37 tables from the preceding four-guest compact observations
still reproduce byte-for-byte. Its historical subset totals remain distinct
from this run's992/960 actual full totals.
[Regression](../../archive/experiments/pp-process-versions/recovery-delivery-data/reader-regression.csv),
[retained cases](../../archive/experiments/pp-process-versions/recovery-delivery-data/regression/outcomes.csv).
An early host read before compiled export finished is also retained as a
FileNotFoundError,not a guest failure. No extra guest was run for either reader
repair.

The compiled arm checks,links and restores the historical **272 originals /
230 scheduler functions**,with2,062 matching entry-byte checks,zero errors and
complete BusyBox bodies equal to separately booted native Linux. All816
object/authority/final-IR files equal the retained PP bundle. Both boots use the
same actual Linux7.1.8 #6 PP image,4 vCPUs/2GiB,TSC read back. Actual hashes and
versions identify this scope rather than a later repository kernel gitlink.
LLVM18.1.3 BPF,GCC13.3.0 native stimulus,existing L1 extensions,inherited
2,048-subprogram ceiling and1,000,000 processed-instruction budget remain.
No kernel,verifier,JIT,budget or KOperation change.
[Runtime](../../archive/experiments/pp-process-versions/recovery-delivery-data/shared-runtime.csv),
[images](../../archive/experiments/pp-process-versions/recovery-delivery-data/images.csv),
[retained artifacts](../../archive/experiments/pp-process-versions/recovery-delivery-data/retained-artifacts.csv).

**Whole image linked in place remains2,334 together,kernel/sched268,canonical
BusyBox144/1,012.** An independent bounded arrival cut checks14 offers:10 fresh
and four previously refused PP entries accidentally reoffered because the
exclusion was applied after selection. All refuse preparation:11 absent trace
sites,two native result/argument contracts and one missing native entry identity.
No zero-gain whole-cohort runtime replay or whole-image compiler/admission batch
runs. The completed offers include already-linked `set_user_nice`,but no
admitted scheduler-policy syscall setter for the current task-entry mechanism.
[Exact arrival rows](../../archive/experiments/pp-process-versions/recovery-delivery-data/arrival-preparation.csv).

This advances PoC5's recovery ownership. Automatic shared-state invariant
inference,two stateful scheduler algorithms,kernel worker/IRQ propagation,
arbitrary sleeping compiled frames,process-death recovery,agent evolution and
a fully compiled runtime remain open. Current policies preserve native
allocator/locking semantics;these results do not establish general PoC6
compatibility.

Raw:`results/rt-pp-recovery-delivery-20261017-01/checked/{native,compiled}/`.
[Exact archives](../../archive/experiments/pp-process-versions/recovery-delivery-data/archives.csv) retain actual frozen
sources,binaries,generated migrations,all guest observations,commands,reader
diagnostics and arrival input/failure records. Both new ZIPs pass full CRC;
the shared835-member PP bundle remains a replay dependency. Guest staging is
retired after each boot;owned completed raw/build paths retire only after this
analysis and CSVs are pushed. Two reusable RT roots remain below3GiB.

After `2566bc9ac` was pushed, [retirement](../../archive/experiments/pp-process-versions/recovery-delivery-data/retirement.csv) removed 4,348 completed files/434,929,664 allocated bytes across seven owned build/raw/reader/preparation paths. The inventory was persisted before deletion and each completion retained. Raw directory citations above are historical. All 7,005 canonical cohort/repair object-authority-final-IR references, both manifests, runtime quarantine, both image pairs, the shared PP input bundle and preceding PP/shared-memory archives remain hash-identical. Compact observations reproduce 27 recovery and retained regression CSVs byte-for-byte, preserving earlier subset scopes. Both exact new archives pass CRC and SHA256. [Readback](../../archive/experiments/pp-process-versions/recovery-delivery-data/retirement-checks.csv). No live reader or foreign path was removed; two reusable RT roots remain below3GiB.
