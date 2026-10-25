# A synchronous inverse for the real entry registration

The compiled runtime now removes its actual rseq entry registration and waits
for callbacks to finish before releasing its link descriptor. KVM observes
eight held removals, eight rebindings with increasing epochs, and a final
removal, alongside the preceding eight two-version switches. Separate native
Linux and compiled guests match1,024 explicit syscall cases and16 BusyBox
workloads with zero failures. A retained duplicate descriptor cannot update a
detached link into a live registration. Stale inverses preserve later bindings.
All130 extracted checks pass:65 preceding-switch checks,63 inverse/history
checks and two unchanged-executable comparisons.

## Selection and boundary

The [preceding step](switch-analysis.md) reached actual BusyBox calls through
original `__x64_sys_rseq`, WK ID3894. This step rechecks completed WK
`125904Z`:93 BusyBox originals admit their own body,78 have closure, and rseq
is the only admitted `__x64_sys_` entry. The [selection extract](remove-selection.csv)
also retains `inode_just_drop` and `shmem_file_open`: both are closed admitted
filesystem operations and the latter writes a live file's mode. They are
appropriate stateful-group candidates, but the existing entry interface does
not cover them. The real KVM loader rejects inode return modification with
`inode_just_drop() is not modifiable`, before processing instructions. The
original shmem operation can return zero, for which stock fmod_ret continues
into the native body. Those verifier and attachment restrictions are preserved.
No selected-function exception or synthetic replacement is introduced.

The next independent runtime prerequisite on the already routed component is
its registration inverse. Previously closing a descriptor could retain the
live registration through another descriptor, and link release itself was
asynchronous. A complete inverse must stop new callbacks independently of
link-object references and wait for old callbacks before reporting success.
This remains one stateless original, not the requested stateful BusyBox group
or an increase toward the80% denominator. The current native-set/open-boundary
stage is unchanged; no native callee or KOperation is added.

Both original versions retain the same RSEQ-disabled body, ignoring its
register-frame argument and returning-38. The original remains a separately
compiled, independently checked direct subprogram. Source executable sections
compare equal to the preceding switch run in both objects, although complete
ELF objects differ in debug/BTF/build metadata. Their checked nonzero signed
32-bit return domain is still the reason the tracing interface suppresses the
native body while registered. No native-body instruction counter is claimed.

## Compiled policy and generic L1 operation

`runtime/link/compiled/load.c` calls existing `BPF_LINK_DETACH` through the existing
privileged syscall-program helper. L1 adds that helper command and a generic
synchronous detach operation for native, non-sleepable tracing links. It
rejects sleepable, session, extension, BPF-target and other link operations;
other link kinds can wait for the syscall program's own Tasks Trace reader.
The restriction is checked on the retained link object, not through a second
FD lookup. It changes no verifier semantics, budget or JIT analysis.

Under the existing trampoline mutex, detach removes this callback from its
ordered registration list and prepares/publishes the remaining image. If
preparation refuses, its exact list position and count are restored. If final
native unregistration refuses, its current image is retained; the previous
last-link path put that image regardless of the returned error. After successful
publication, Tasks RCU, ordinary RCU and Tasks RCU grace periods drain the
entry prelude, non-sleepable execution and return epilogue. Existing image
retirement remains responsible for physical image lifetime. The mutex serializes
cold update/removal through the grace periods; ordinary calls gain no journal
lookup or switching counter.

Detached links retain their program reference until their last descriptor is
released. Update refuses-ENOENT on a detached link; repeated detach succeeds.
Later release skips a callback already removed, avoiding a second decrement.
The API does not resurrect a registration, even if an external descriptor
keeps the link object alive. Native/BPF source execution after removal is
measured separately from registration/reference ownership.

`runtime/link/compiled/tracing.c` records REMOVING while waiting. A refusal restores
BOUND. Successful detach records DETACHED before descriptor close; close failure
retains that state and descriptor for cleanup retry, rather than claiming a
live registration was restored. Successful close clears descriptors and leaves
EMPTY. The epoch remains: a new bind increments it, with overflow refused
before attachment. The preceding bind implementation always reset it to one;
a saved first-incarnation inverse could therefore match a later registration.
The KVM controls test both initial and immediately preceding stale epochs.
This state belongs to the runtime's actual entry registration, not a synthetic
replacement for Linux timer/work/source effect discovery.

The cold owner retains exclusive descriptor ownership. No close failure,
allocation failure or partial text-patch fault is injected in this run, so the
cleanup-retry and list-restoration paths are implementation contracts rather
than measured exhaustive rollback coverage. General source effects and
all-user migration still require their complete ownership/drain protocols.

## Actual KVM histories

Final raw output is `results/rt-rseq-remove-20261014-02/`: source snapshots,
frozen component/runtime compiler recipes, objects, verifier logs, both KVM
consoles and full case/counter/journal output. The configuration is four vCPUs
and1 GiB per guest. Native and compiled run separately against the same new
L1 image; native keeps the original entry throughout. Its diagnostic source
thread completes normally, without an artificial native-kernel hold.

The first eight switches replay the preceding complete test, including40
invalid/stale updates,512 varied cases and eight BusyBox workloads. It again
checks immutable version-local direct calls and synchronous old-callback drain.
The next eight trials hold one compiled callback before its original call.
A second thread invokes the compiled registration inverse. Actual source probes
observe that new calls stop entering the removed callback while removal is
still waiting and its journal says REMOVING. Every held callback keeps the
same first/last version marker and completes without timeout.

While the callback is held after entry removal,64 explicit syscalls and a
65-startup-call BusyBox workload execute through the now unregistered native
entry. The source counters remain unchanged for that entire window. These
removed-window calls receive no compiled-execution credit. Release permits
old callback completion, synchronous inverse return and owned descriptor close.
A diagnostic duplicate was retained before removal: update on it returns-2,
repeated detach returns0, and its later close causes no duplicate removal.
Rebinding the next compiled version advances epochs9 through17. Inverses
from epoch one or the preceding registration return-116 and preserve the
complete rebound journal; a following actual source call executes the new
compiled program. A ninth, final inverse removes the last registration before
source descriptors close.

Compiled counters finish at42366 and43902 completed original calls, totaling
86268. The independent stable syscall-exit observer counts87308 exits; the
1040 difference is exactly the eight explicitly unregistered windows, each
129 case/workload calls plus one probe observing entry removal. Every compiled
entry/direct-original/completion counter agrees, with zero bad versions or
returns. Native has2344 exits and zero compiled source calls. The independent
observer is outside the replaced trampoline, whose old fexit path can be
skipped during image retirement. The larger dynamic probe count is scheduling
and observation traffic, not workload gain or a new BusyBox census.

All1,024 fixed cases compare equal, including512 during removed windows. All16
BusyBox outputs, each16 lines, compare equal. Eight active workloads contribute
520 compiled BusyBox startup entries; the other520 startup entries occur while
unregistered and remain native. The closed source originals and their180-slot,
five-function objects retain JIT sizes886/887 bytes and verifier work387/388.
The larger compiled manager verifies at370 processed instructions; the limit
stays1,000,000. Those counts do not prove a general ownership or reclamation
protocol.

| Removal observation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Entry removal observed from thread start |0.976 ms|1.040 ms|26.866 ms|
| Full synchronous inverse return |241.362 ms|249.686 ms|254.556 ms|
| Held callback release to inverse return |156.322 ms|182.546 ms|192.227 ms|

The first measure includes thread startup and probing, and is an upper bound
on publication observation. Full removal includes the deliberately held callback,
BusyBox work and native grace periods. Instrumented ordinary syscall medians
are190 ns in both guests, with maxima25.288 us native and21.740 us compiled.
These include clocks and diagnostic instrumentation, not an isolated measure
of switching support. Source binding remains direct; no hot-call ledger access
is added. The earlier switch replay observes2.057 ms median publication and
248.877 ms full update return; different scheduling prevents causal comparison
with the preceding report's timings.

## Image and attempts

[Attempts](remove-attempts.csv) records four raw roots. Image attempt
`results/rt-rseq-remove-image-20261014-01/` compiles the initial two changed
native objects; its owned native link is interrupted before completion when
review finds the last-link error path discarding its image even on refusal.
It supplies no KVM image or execution claim. Image attempt02 includes the
correction and completes. Its exact three-file source snapshots and patch
are retained against kernel base
`ad46fc7cc3d647fb05387edb6759874233caa813`. Only syscall/trampoline objects are
newly compiled; retained native Linux objects, including the existing strict
verifier, are relinked in place. No canonical IR, BTF or image is copied.

The generic L1 change is kernel commit
`db1c360d9f9d05aafb2942eb63e0d286b59e5f0c`.
The final image is `.build/rt-rseq-remove-20261014-02/image`, bzImage SHA256
`66a163cd736992ead9f246b98eeec3640a79cafa459ab1db310e656a1b9a344c`.
Its actual rseq BTF ID is27493, rather than the preceding27492. The existing
matching-image type/BTF preparation is reused, with the unchanged frozen
component/runtime compiler bundles retained separately. The reused version
object's Linux7.1.8/#6 date is not a new source revision identity. Checkpatch
reports zero errors and zero warnings for the three-file patch.

`results/rt-rseq-remove-20261014-01/` runs this candidate compiled policy on the
preceding image. Native completes its full oracle. Compiled execution completes
the earlier eight-switch history, then the old helper refuses the first inverse
with-22. The retained refusal row shows state BOUND and epoch9 unchanged; the
held callback is released before the controller exits7. This is an expected
missing-operation counterexample, not a successful removal. Both this run and
the final pair retain the actual filesystem-target policy refusal. Attempt02
then completes both guests on the new image. Reports distinguish failed
preparation/execution from the final successful histories.

Expanded owned raw work is compressed, checked and removed only after this
analysis and extracts are pushed. Existing canonical inputs and images remain
in place. There is no whole-image eBPF batch, new native boundary binding,
KOperation, verifier relaxation or project-specific JIT/cache.

## What remains

The source rseq stub performs no timer/work/callback registrations; this test
owns the runtime's one real entry registration and its inverse. It does not
complete the general effect ledger, a stateful BusyBox group, lock/interrupt/
wait handover, saved source references or all-user layout migration and rollback.
Program objects remain loaded through the trials; physical code/storage free
is not measured. Extending complete typed entry replacement to the admitted
filesystem groups remains the actual routing frontier, with their original
write authority, return semantics and source registration lifetimes preserved.
