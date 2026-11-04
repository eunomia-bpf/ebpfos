# Accepted signals survive refused publication and removal

The existing original `recalc_sigpending_tsk` component now has a separate
native/compiled KVM differential for accepted signals across failed publication,
whole-call switching, failed removal and retry. Each guest accepts **27 distinct
realtime-signal payloads**. All arrive once, in source order, with an empty
queue afterward and the exact previous signal mask restored. BusyBox handler
output agrees, including work completed after both kinds of failure.
Replacement coverage stays **18 of 1,012 BusyBox entries (1.78%) in nine groups**;
19 distinct original bodies have execution evidence. This adds recovery evidence,
not another admission, source registration idiom or layout migration.

The [105 new checks](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/checks.csv) pass alongside the
[103 preceding signal checks](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/preceding-checks.csv),
85 member checks, 95 timestamp checks, 75 tracefs lifetime checks and the
inherited reports. These scopes overlap. All nine existing groups execute their
72 held switches again. No source, runtime algorithm, kernel rule, native-set
registration, KOperation or verifier limit changes in this step.

## Publication failure retains current work

Before each of eight signal switches, the controlling task blocks a dedicated
realtime signal and queues three different payloads to its actual thread.
An actual program for another Linux entry is supplied as the proposed target.
`BPF_LINK_UPDATE` refuses EINVAL. The compiled C runtime recovers to IDLE with
unchanged bindings and set epoch; its transaction token advances, preventing
reuse by an older request. A stale inverse request then returns ESTALE without
changing the journal. All eight other component journals are directly compared
at each refusal. BusyBox completes 16 signal handlers after recovery.

The accepted payloads remain pending through that completed work and the next
successful switch. The existing CPU-1 old call is released only after the
CPU-0 publisher has entered UPDATING, observed from CPU 2. Each held call ends
in the version where it began, without diagnostic-loop expiry. After commit,
three timed waits return exactly the three original payloads in order; a fourth
returns EAGAIN. No pending count or source object is restored from a snapshot.
[Failures](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/failures.csv),
[boundaries](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/boundaries.csv),
[payloads](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/receipts.csv).

## A refused inverse keeps the registration live

Three further payloads are accepted before removal begins. The test replaces
only the update journal's link descriptor with the live program descriptor,
causing a real descriptor-class EINVAL from `BPF_LINK_DETACH`. The compiled
inverse retains REMOVING, cursor zero, epoch 9 and the existing binding. Another
publication refuses EBUSY without modifying that state. All other journals
remain unchanged. More BusyBox handlers finish while the actual compiled
signal entry continues receiving calls; the already retired version remains
stopped. [Call progress](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/inverse-progress.csv).

The test repairs only the deliberately replaced descriptor, retaining the
failure, cursor, transaction token, binding epochs and current source state.
The next compiled inverse invocation succeeds, reaching ABSENT at epoch 10.
Both retired counters then stay stopped under another BusyBox workload.
Signals accepted before removal remain pending after the inverse and are
consumed exactly once afterward. Removing the entry registration does not undo
accepted signals or completed handlers.

The journal and recovery execute in the existing verified C runtime. C++ supplies
libbpf transport, deliberate descriptor faults, Linux signal operations and
observations; Python builds, transports and extracts reports. The component's
source does not itself register callbacks, timers or work items. This test
therefore establishes no complete ledger for those source effects.

## Measurement and retained attempts

Final evidence is `results/rt-busybox-pending-effects-20261015-02/`: separate
four-vCPU, 1-GiB native and compiled boots on the existing L1 image. The native
guest runs original Linux with read-only observations. The compiled guest
executes original Linux source translated by LLVM 18.1.3, the existing byte
operation and the component replacement substrate. L1 is kernel commit
`948cc21f6`, Linux 7.1.8 #6; its approved memory/global-contract checks and
replacement substrate mean it is not an unmodified upstream kernel. The image
SHA256 is `9f9942cc643322660bb6c080742c80efdf2a50f5db0194d0c10d3d696a15cf1d`.
All logged verifier limits stay 1,000,000.

The eight refused publications have median **31.135 microseconds** including
compiled runtime invocation and transport. Stale inverse checks have median
21.695 microseconds; the single failed detach takes 22.470 microseconds and
the excluded publication 21.330 microseconds. The eight successful held signal
switches have median **410.991 ms** (193.941–610.956 ms), including diagnostic
holds, entry changes, grace periods and transport. Four ordinary queue cases
have medians 45.250 microseconds native and 46.520 microseconds compiled, eight
samples each. These instrumented workload timings do not isolate ordinary
source-call overhead. [Timings](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/timings.csv),
[switch and queue-case timings](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/preceding-timings.csv).

The compiled signal versions complete 46,777 calls, including 44,128 labeled
BusyBox calls, with zero bad results and 16 true-flag checks each. While removal
is refused, the active version completes 128 further BusyBox calls; the retired
version's complete observation stays unchanged. The native observer continues
through the absent-entry workload and ends at 46,534 calls and 44,250 BusyBox
calls; unrelated totals are not equated. The source versions process
5,580/5,591 verifier instructions and the manager 4,113, with the same budgets
as before. [Counters](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/preceding-counts.csv),
[verifier work](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/preceding-verifier.csv).

The source modules and field tables match the preceding same-image signal
run. All **84 executable sections** in the 18 component objects and manager
match byte for byte. The prior native/compiled KVM evidence is reused for that
comparison; it is not called a fresh unfeatured regression run. The complete
existing workload and switch protocols run again in the two current pairs.
[Executable comparison](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/executable-regression.csv),
[source comparison](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/source-regression.csv).

The initial complete pair is retained at
`results/rt-busybox-pending-effects-20261015-01/`. The final pair adds direct
other-journal reads at the stale inverse and failed-removal boundaries.
Its first compiled attempt is interrupted during result transport; the
incomplete archive is retained and receives no verdict or execution count.
The compiled guest is rerun with the same built objects and controller, using
the completed native result from that run. Both final archives are complete.
The runner, resume command, source snapshots, verifier logs and compressed work
remain raw. No canonical IR, BTF or image is copied; the preceding generated
L1 image is restored from its compressed retained archive. The step build is
retired after publication, leaving the older RT image build only.

## Further component interfaces

Selection still uses WK's completed open-boundary table at 20261014T221552Z.
Five selected functions are compiled, own-body admitted and closure complete
there, including the existing signal writer. Host preparation of four further
candidates identifies actual interface limits before attempting execution:
`sane_fdtable_size` has no FUNC in this execution image; `rw_verify_area` has
an unbounded primitive position-pointer context; the current C++ write contract
refuses the file-reference writer's existing atomic64 footprint and the timer
updater's non-scalar writes. The position-pointer case is an interface/code
inspection, not a submitted verifier rejection. None is loaded, executed or
counted here. Earlier restored-tool and current-tool failures stay distinct in
`results/rt-fileref-entry-source-20261015-01/`.
[Completed WK selection](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/wk-selection.csv),
[preparation results](../../../archive/experiments/rt-component-runtime/native-entry/pending-effects-data/candidate-preparation.csv).

Source layouts remain unchanged. Complete users and aliases, source-effect
registrations, saved task/interrupt frames, joint all-user BTF migration and
rollback, and physical code/storage retirement remain open. The diagnostic
call observations and holds establish no zero ordinary-call overhead. These
finite schedules do not prove arbitrary concurrent replacement preservation.
