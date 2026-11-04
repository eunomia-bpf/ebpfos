# A real containing-object refusal leaves eight BusyBox components intact

**Seventeen original entries remain replaceable in eight groups.** The next
selected original, `set_tracefs_inode_owner`, cannot yet be published through
its actual native entry. Both compiled versions reject a read of the enclosing
`tracefs_inode` through a pointer typed only as `inode`. This step keeps that
check and measures recovery: compiled C closes prepared program descriptors,
refuses delayed cleanup and preserves every active component journal. The
subsequent existing BusyBox switches and separate native differential pass.
No new original is counted toward the 1,012-function BusyBox denominator.

## Selection and actual contract

WK's [completed selected row](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/wk-selection.csv) admits the original
body and closure under its scoped measurement. RT uses the matching retained
execution image's unmodified `fs/tracefs/inode.o`, rather than copying canonical
IR or substituting a function. This small writer is reached by tracefs
permission and attribute operations, owns real UID/GID updates and has no
external callees or source registrations. It was selected to extend the
existing tracefs workload from a directory predicate to live inode state.

The source has one pointer parameter and a void result. Actual BTF FUNC
**57836**, prototype **18893**, supplies an `inode` pointer. The source's
[authority tables](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/writer-fields.csv) permit exactly four bytes at
offset eight and four at offset twelve for the original writer. The compiled
loader installs these tables before verification. Authority over those two
fields supplies no authority or allocation extent for the containing type.
Version two uses ordinary O3 on the same source; both versions retain the
source's `tracefs_inode` flag read at offset **520**, width eight, beyond the
**504-byte** `inode` type. The actual verifier rejects this read. There is no
larger guessed parameter, new source guard, scalar-pointer substitution or
verifier relaxation. A compiled caller would have to establish the enclosing
allocation and its lifetime before this body could use that contract.

## Measured preparation and reversal

The [eight transition rows](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/candidate-history.csv) are real KVM
requests to the compiled C `ebpfos_program_batch` implementation:

1. The first writer load refuses with EACCES, leaving an empty journal at
   epoch one.
2. Two valid, unpublished original timestamp roots load at epochs two and
   three. These are separate preparations of the existing component objects;
   neither is attached or invoked.
3. Cleanup using epoch two refuses ESTALE and leaves both descriptors live.
4. The second writer load refuses EACCES. The compiled journal closes both
   accepted descriptors, empties its prefix and advances to epoch four.
5. A later valid preparation advances to epoch five. A delayed inverse using
   epoch three refuses, preserving that program; the matching inverse closes
   it and advances to epoch six.

Every transition compares all eight active registration journals byte for
byte with their pre-preparation state. Actual program-info reads confirm live
prepared programs; `fcntl(F_GETFD)` confirms their descriptors are closed
following the inverse. The refused writer objects' observation maps remain
zero. The candidate transport invokes only load and inverse operations,
never attach, publication or source execution. Descriptor closure does not
establish physical code/map reclamation: the diagnostic still owns BTF/map
handles until its final object cleanup.

The product change enables this existing verified C preparation journal in
the eight-component manager. There is no native replacement/recovery policy.
The accepted timestamp prefix is validation of resource preparation and its
inverse, not another replaceable source entry or a source-effect ledger.

## Native comparison and retained BusyBox work

Both guests observe the **original native** tracefs ownership writer. Each
runs 48 [ownership cases](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/owner-cases.csv): root inheritance, an
explicit UID, changed root ownership, an explicit GID, and preservation of
both explicit fields under further root changes. Device/inode identity stays
constant within each boot. All field results match between guests. The first
trial exercises fresh inherited fields; later trials intentionally retain
Linux's explicit-ownership flags. These observations establish the workload's
native path and preservation after refused preparation; they are **not an
executed compiled-writer differential**. Every count row says
`original_native`. BusyBox performs stat and access checks in all eight phases.

All eight previously admitted source modules and sixteen authority tables
remain [byte-identical to the fresh preceding pair](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/source-regression.csv).
The inherited reports check the actual original entries, in-flight switches,
partial-publication reversals, eventfs deletion/recreation, timestamp writes,
retired counters and registration inverses against separate native Linux.
The new preparation refusal leaves these publications available.

[Check scopes](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/checks-summary.csv), [verifier outcomes](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/verifier.csv),
[prepared programs](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/prepared-programs.csv) and
[timings](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/timings.csv) retain their distinct meanings. The inherited
budget checks include failed load logs; they do not turn a refusal into an
admission. The reports contain **83 candidate checks**, **95 timestamp checks**,
**75 lifetime checks**, **430 inherited current checks** and **424 fresh
preceding checks**; their scopes overlap. The C manager admits at **3,986**
processed instructions; each final writer refuses at **97**, and valid
prefix roots admit at **5,683/5,681**. The read-only native observer admits
at **23**. Budget remains 1,000,000 for both success and refusal.

The [64 held-call histories](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/existing-group-switches.csv) contain
eight switches in each existing group. Median switch times range from
**353.629 ms** for the fault-address group to **3,637.076 ms** for the primary
eight-entry group, including deliberate holds, publication and transport.
Five candidate loads have median **40.493 ms**; three inverse requests,
including two stale refusals, have median **25.010 us**. These are small
finite cohorts, not steady-state call timings.

Load/inverse timings include transport and verifier work; ownership
case times execute the original native writer in both guests. No isolated
ordinary-call overhead or zero-cost switching claim follows.

## Failed attempts and execution identity

[Run history](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/run-history.csv) cites every raw directory:

- `results/rt-busybox-owner-20261015-01/` and `-02/` stop before KVM on an
  unnecessary ambiguous `dentry` header request. Requesting only the adapter's
  actual `inode` type preserves prototype-selected layout checks.
- `results/rt-busybox-owner-20261015-03/` passes the native ownership cases but
  aborts the compiled controller on the real containing-type rejection,
  after 151 processed instructions with the deliberate hold diagnostic.
  Removing that unused hold for refused preparation yields the final97;
  neither code shape is admitted. No writer switch occurs.
- `results/rt-busybox-owner-20261015-04/` tries fresh tracefs instances. Native
  Linux returns UID 1000 where the diagnostic expected 1008 after changing an
  instance directory. That expectation did not describe this file's actual
  inheritance root. The raw mismatch is retained; no compiled guest runs and
  no instance inheritance claim is made. The final workload uses the directly
  measured mount-root path.
- `results/rt-busybox-owner-20261015-05/` completes both guests with explicit
  refusal recovery and the eight-component workload. Its initial manager
  header omitted the existing program-journal include in the new mode. The
  header was corrected and re-frozen **before** manager compilation; both
  header versions and the repair record remain in raw evidence.
- `results/rt-owner-timestamp-regression-20261015-01/` is the fresh preceding
  eight-component native/compiled pair; its timestamp, lifetime and earlier
  reports pass independently.

The [execution table](../../../archive/experiments/rt-component-runtime/native-entry/owner-data/execution.csv) records four-vCPU, 1,024-MiB
KVM guests using the same retained L1 image, SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
It contains the recorded generic typed-store/global-contract extensions and
exclusive-entry substrate at kernel pin `afcb9745d94a`. It is **not an
unmodified stock kernel or the latest WK checker**; WK's body admission does
not transfer to this actual-entry context. Compiler/runtime bundles and the
context packager are frozen in each raw run. Verifier budget stays 1,000,000.
No kernel change, new native registration, KOperation, whole-image batch or
new RT build tree was made. Raw outputs are compressed; expanded step work
is removed only after its analysis and CSVs are pushed.

Complete source-effect discovery, enclosing-object/caller proofs, all live
layout users and aliases, joint migration and rollback, arbitrary saved frames,
runtime-independent handover and physical reclamation remain open. Layouts
are unchanged throughout these measurements.
