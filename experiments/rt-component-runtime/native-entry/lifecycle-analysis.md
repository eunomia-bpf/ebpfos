# Compiled registration inverses for the live filesystem group

The runtime now removes and reactivates the three actual BusyBox filesystem
entries as a retained registration set. Separate native/compiled KVM boots
match512 explicit file cases and24 BusyBox outputs. Eight removal trials hold
an old file-open callback: its entry stops admitting new compiled calls before
the old callback finishes, and the callback retains its original version.
Nine complete group removals, eight reactivations and eight partial-activation
rollbacks finish without failure. All119 extracted checks pass:48 from the
fresh preceding-switch replay and71 from the new lifecycle and source checks.
The earlier130 rseq checks are rechecked from retained raw output on this same
image; they are not another execution in this step.

## Scope and original source

The group remains `inode_just_drop`, `pid_delete_dentry`, `shmem_file_open`
and its closed `generic_file_open` helper. WK's later completed `144219Z`
open-boundary measurement still admits all three selected roots with closure
(IDs13452,14510,11364); pending `163005Z` supplies no replacement count here.
This step completes registration ownership for the existing group rather
than adding another BusyBox function. The80% target remains open.

[Source regression](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycle-source-regression.csv) confirms
that the selected four-body source bitcode and both per-function write tables
are byte-identical to the previous group run14. Live objects are still the
execution image's configured inode/dentry/file objects; the earlier160/168-byte
configuration distinction remains. No object is copied per call. Members are
static direct subprograms in their actual entry context, with global read
helpers; the constant drop body remains folded into its adapter. There is one
component object per compiled version, with unchanged live type layouts.

The previous controller removed each member separately. A complete component
registration inverse needs retained progress and one epoch for the set's
lifecycle, so cleanup cannot leave an apparently publishable partial set.
The new policy is product `runtime/link/compiled/tracing_set.c`, compiled through
the frozen project pipeline into admitted eBPF. C++ supplies syscall transport,
observations, workers and workload launch. No kernel, KOperation, native
registration, verifier rule or compiler pass is changed in this step.

## Retained removal and activation policy

`remove_begin` checks the current set epoch and all live member bindings,
reserves epoch capacity and records REMOVING with a zero inverse cursor.
`remove_step` removes one member in reverse order using the existing compiled
synchronous tracing inverse. It does not advance past that member until both
entry removal/quiescence and descriptor close succeed. A refusal retains its
cursor and REMOVING state; the underlying binding retains BOUND on detach
refusal or DETACHED on close refusal. A later step can retry cleanup. The
final inverse records ABSENT and advances the set epoch once. Source program
descriptors remain owned throughout, ready for reactivation.

A partial removal is deliberately visible as a partial compatible entry set.
Update, another begin, and bind refuse EBUSY in that state. There is no claim
of an atomic all-root view. Each entry's local call graph remains immutable,
and each synchronous inverse drains its actual old callbacks. Ordinary source
calls inspect neither this journal nor its cursor.

`set_bind` requires ABSENT, empty member bindings, available epochs and a
prepared named/typed compatible program set from its cold owner. It binds in
order and records the applied prefix. If a binding fails, BIND_RECOVERY removes
that prefix in reverse order. Complete reversal returns to ABSENT without
advancing the set epoch; individual binding epochs retain their history.
Recovery failure retains the cursor and blocks another publication until
recovery succeeds. A successful whole bind records IDLE and advances the set
epoch once. One serialized cold owner retains descriptors, prepared target
membership and all command state. The API does not discover targets/users or
supply concurrency between multiple journal writers.

Completed filesystem operations are never restored from a journal snapshot.
Removing a callback registration cannot undo its completed source effects.
Only the newly installed runtime registrations are reversed. Detach/close
failure and inverse-allocation failure are implementation paths, not injected
coverage in this run. The measured bind failure is real kernel EBUSY, not a
synthetic policy return or corrupted live descriptor.

## Actual KVM histories

Final raw output: `results/rt-native-entry-lifecycle-20261014-02/`. The same
retained L1 image runs four vCPUs and1 GiB per guest, once with all native
bodies and once with the compiled group. The first portion freshly replays
the previous eight switches, eight wrong-target update rollbacks,256 file
cases, eight BusyBox workloads and19 refusal/return controls. These are
[the prefixed preceding-group tables](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/prior-checks.csv).

The new portion performs eight alternating removal/reactivation cycles. Each
cycle holds an old shmem callback using a worker TID initialized before load.
Compiled C begins removal; a second test thread runs its first inverse on
shmem. Concurrent native open probes observe that the old compiled entry
counter stops changing while that held worker is still inside the old
callback. After the first synchronous inverse returns, the journal is still
REMOVING with cursor1, shmem EMPTY and the other two entries BOUND. Four
partial-state/stale-step controls preserve the entire journal. The remaining
two inverses finish, with empty descriptors in all three member records.

The ABSENT interval runs32 explicit write/read/unlink cases and one16-iteration
BusyBox tmpfs/proc workload. All six version/entry observation structures
remain unchanged during each entire interval; those calls are native and
receive no compiled-execution credit. Native Linux run separately matches
all256 absent cases and eight absent workload outputs.

Reactivation deliberately supplies the same inode program twice. The first
registration succeeds; the second conflicts with that exact exclusive native
target and returns EBUSY. Compiled recovery removes the first registration,
closes its link descriptor and leaves all members EMPTY, cursor0 and the
unchanged ABSENT epoch. Another BusyBox workload is launched around this
failed activation and subsequent successful bind; its eight outputs match
native. Its exact calls are not attributed to a specific partial publication
window. Completed I/O survives the reversal.

Correct prepared programs then bind all three entries. The live set epochs
progress9→10→11,11→12→13 through23→24→25. Member epochs increase across
rebinds, including the refused activation's temporary inode binding. Old
active and absent-incarnation commands refuse ESTALE without changing any
journal byte. Each reactivation is followed by an actual shmem source call
in the new version. A ninth final group removal closes all remaining links
before the six source descriptors are released.

One actual tmpfs file remains open across each removal and reactivation. The
controller writes it before removal, rewinds and writes new data while ABSENT,
and reads those completed bytes through the same retained descriptor after
reactivation. All eight retained-file checks pass in both guests. This tests
that the registration lifecycle preserves completed file contents and object
identity; it does not establish complete file/alias ownership for relayout.

[The64 lifecycle guards](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycle-guards.csv) cover partial
removal, stale steps and old-incarnation commands. [All144 counter snapshots](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycle-counts.csv)
conserve entries/completions with zero bad file-mode readbacks. These are
snapshots, not an independent whole-kernel call census. Source timers/work are
not registered by these bodies; this is their actual runtime entry ledger,
not automatic discovery of general Linux source registration effects.

## Cost, verifier work and failure

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycle-timings.csv) distinguish waiting from activation:

| Operation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| First held entry inverse |247.842 ms|455.783 ms|463.287 ms|
| Complete three-entry removal |735.739 ms|1,357.751 ms|1,374.301 ms|
| Failed activation and inverse |268.551 ms|382.183 ms|573.464 ms|
| Successful three-entry activation |3.492 ms|3.820 ms|4.301 ms|

Inverse times include the deliberately held callback and existing L1 callback
grace periods. The boolean entry-removal observation has no publication-time
measurement, so the first inverse time is not an entry-publication latency.
The fresh ordinary open/close batches measure496.8 ns median native versus
722.9 ns compiled. They include entry trampolines, test counters and worker
matching, and do not establish zero overhead or isolate journal machinery.
No ordinary-call journal lookup or new switching counter is added.

[Program readback](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/prior-programs.csv) remains10/62/210 slots
and10/62/212, with JIT bytes67/376/1,259 and67/376/1,269. The expanded compiled
manager verifies at3,945 processed instructions. Final shmem programs verify
at390/408, proc at71 and drop at9; every limit stays1,000,000. Frozen
component/runtime LLVM18.1.3 recipes, all objects, source snapshots and real
KVM commands/consoles remain in raw output. Kernel image source remains
`afcb9745d94aecc2c106f8908342d2ff27172d3b`; the executed bzImage SHA256 is
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7` at
`.build/rt-native-entry-20261014-01/image-final`. No image is rebuilt/copied;
newer concurrent gitlinks do not identify this executed image.

[Attempts](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/attempts.csv) retains both new raw roots. Run01's
native oracle completes; the compiled manager admits at3,945, but expanding
the diagnostic worker list from8 to16 makes accumulated equality paths exhaust
the shmem program's verifier budget at1,000,001 (16,333 total states, peak66).
It returns -28 before any filesystem registration attaches. No compiled
filesystem execution is credited to that attempt. Stopping the fixture search
at its first matching TID preserves membership semantics and avoids carrying
all comparison results to the final branch. Run02 completes both guests and
the full history. This is a diagnostic C repair, not a Linux source rewrite,
compiler admission gain or budget change. The much smaller final verifier work
belongs to that changed diagnostic search, not to a new source algorithm.

The first timing extraction accidentally included eight quick busy-state
controls in the failed-activation sample. It was corrected using each trial's
operation order: its last EBUSY bind is the actual partial activation. The
initial mixed timing summary is retained in raw output; the committed timing table has
eight actual failures, separate from64 guards. No KVM repeat was needed.

## Remaining work

This completes measured removal/reactivation and partial-activation reversal
for the current compatible filesystem entry group. Automatic source effect
collection, complete live object/reference/user ownership, wait/interrupt
handover and atomic code/type migration with rollback remain open. The
existing generated migration engine is measured separately; these filesystem
layouts cannot change until all their native/compiled users are accounted
for. Physical code/storage reclamation and80% BusyBox replacement are not
established. Expanded owned failure work is compressed and removed only after
this analysis and its extracts are pushed; canonical inputs and the image stay
in place.
