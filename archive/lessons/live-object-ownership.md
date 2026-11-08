# Redirecting methods did not transfer a live object

Switching an ops pointer or reaching a callback does not show that a component owns the object’s entire state, concurrent operations, callbacks and eventual retirement.

## What happened

The [phase record](../history/2026-06-to-09-phases.md) distinguishes the 2026-08-15 synthetic CELL from the already-open tmpfs experiment. [55197fe6](https://github.com/eunomia-bpf/ebpfos/commit/55197fe6) and `5e06b5e` recorded bounded read/write migration with hand-written providers, raw `results/streaming-v3-kvm-20260815T205139Z/`. The [retired takeover records](../history/toolchain-before-end-state/retired-takeover/experiments/) cover file, network, block, memory and device routes with explicit boundaries. [Abandoned paths](../history/2026-10-01-abandoned-paths.md) retired the manual components; [October removal](../history/2026-10-06-transitional-removal.md) retired native-object takeover routes.

The 2026-10-01 [E1 routed differential](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md) exposed poll mask `0x4` versus native `0x5` while poll still ran natively against the original pipe. Routing the extracted poll body to the persistent constructed pipe repaired that mismatch. An EOF control also needed initial `r_counter`/`w_counter` equal to one. The final 100-operation seed-7 trace and focused EOF trace matched in four-vCPU KVM, but the harness constructed an empty, single-handle object rather than transferring live Linux state. Raw: `results/e1-lease-20261001/{diff-short2,diff-100-guest,diff-edge-guest}/`. Inference: splitting operations across two state instances preserved method signatures while changing the object protocol. Early controls must include poll/EOF/close and the exact state instance each method observes; bounded matching does not establish automatic ownership or exhaustive concurrency.

The October 1 [whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md) separates its read-only BTF kprobe at `results/e3-20261001T075939Z/` (head=1, tail=0, ring=16, readers=1, writers=1, first_len=1) from the quiesced one-byte snapshot at `...T080547Z/`. Payload came from tee without consuming the native pipe; the BPF probe did not dereference pipe pages. The record explicitly says this is not live migration and still needs call gating/draining, provider publication and state import. Its 30,000-record native route baseline therefore cannot be combined with the separate one-byte export to claim a cutover.

## Root cause

Inference: narrow method coverage and publication evidence could be generalized beyond the actual object protocol. Manual providers demonstrated a scoped replacement result but not automatic compilation of Linux.

Inference: separately successful metadata, byte-copy and routing fixtures can look like one completed ownership transfer if their different objects and execution windows are omitted. The E3 documents retained those boundaries rather than making that claim. [E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md).

## Options and trade-offs

A bounded provider demo gives useful migration and rollback oracles cheaply, but cannot establish the source closure or complete subsystem ownership. Native-object routes preserve existing object identity while increasing integration and retirement work. Compiling the actual source and its effect/lifetime protocols is harder; it preserves Linux behavior and fits design P2/P5. Keeping data in place avoids staging cost, but migration and concurrent access still need proof.

tee is a small, non-consuming Linux oracle for bytes in an already quiesced pipe, but supplies native copying and no atomic live-export protocol. BTF metadata alone omits payload and concurrent ownership. Completing the old gate/drain/import route would add synchronization and staging work; today's compiled constructors and typed in-place data avoid that native takeover mechanism while retaining the real lifetime obligations. Stock acceptance of the metadata probe proves neither protocol completeness nor performance. [E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md), [current design](../../docs/design.md).

## Decision and rule location

[Design Components, data and versions and Safety](../../docs/design.md) governs typed data, effect rebinding and quiescence. Native-object takeover routes appear only in history.

## Notice it early

Inventory all readers, writers, operations and deferred effects, including teardown. State exactly which original object and operations a KVM run exercised.

## Related lessons

[function type safety units](function-type-safety-units.md), [effect ledger retirement](effect-ledger-retirement.md), [switching rollback state](switching-rollback-state.md).

## Data lifetime after removing all compiled versions, October 13

[RT's storage ownership differential](../archive/experiments/rt-component-runtime/owned-storage-analysis.md)
removes every independently loaded accounting program and closes its bootstrap
map descriptors after a completed original Linux update. Without a data owner,
all eight map IDs disappear and fresh compiled code observes initial total/data
counters 101/19. The separate native source retains completed state, reaching
137/55. Valid source admission and successful code removal did not preserve the
object's lifetime; earlier replacement tests retained another descriptor.

Compiled C now acquires the existing stock map reference independently of code
and keeps it through removal and compatible reactivation. All 1,216 private
bytes and one map ID survive eight gaps with no component code loaded; partial
absent publication rollback retains completed work. Nine saved-handle release
controls refuse after ownership reuse or removal, including eight numeric FD
reuses. Final explicit data release observes eventual ENOENT, following the
[existing deferred-destruction distinction](deferred-bpf-object-destruction.md).
The primitive grants no typed pointer or layout/alias proof. One explicitly
inventoried private object is covered; general Linux object/producer discovery,
real process-mm lifetime and live BusyBox entry binding remain open. Design
owns the existing lifetime and preservation obligations; no new rule is added.

The [subsequent accepted-input differential](../archive/experiments/rt-component-runtime/data-arrivals-analysis.md)
shows that holding a data descriptor is only part of its lifecycle. An owner-only
release closes it with one waiting input and zero code frames. All 144 accepted
operations still complete once, but every fresh compiled map resets completed
accounting to 101/19. Conserved input counts do not establish object preservation.
Compiled data destruction now inspects all supplied execution and accepted-input
records under the acceptance writer. Waiting or claimed input blocks it; after
fresh zero inspection, destruction clears the reference and object-bound
acceptance refuses ENODEV. Separate native/eBPF KVM matches 145 completed inputs
and 338 source calls, including nine pending-only destruction refusals with no
component code/frames. A claimed operation can still await client completion
after its source frame ends. Full external alias/producer discovery remains open;
the rule remains Design Safety rather than a new descriptor or provenance gate.

## Original mutable globals during code replacement, October 14

[RT's scheduler placement analysis/CSVs](../archive/experiments/rt-component-runtime/placement-group-analysis.md)
retains the owned runqueue map but recreates Linux's original scheduler-setting
maps on each new load. Native completes 144 requests correctly; compiled
execution reports eight resets across eight switches, with 127 differing setting
observations. The original source bodies and completed-call counts still match.
An explicit owned record did not cover all mutable storage used by its code.

Code versioning now keeps original data names when sharing storage; the loader
retains every supplied writable data allocation. Actual ELF DATASEC field names,
offsets, extents and BTF shapes enter publication layout compatibility, so equal
map size alone cannot excuse field reorder or type change. libbpf supplies real
ELF offsets where raw LLVM BTF still has placeholders. Compatible initializer
changes do not reset current state. Both final KVM guests pass 144 requests and
eight replacements/partial-publication rollbacks, retaining four map IDs through
nine loads. Immutable data stays private. This repairs supplied private storage
retention; general source object discovery, live kernel references and physical
storage retirement remain open. Design owns the existing data-lifetime rule.

## Same-thread copies of outgoing lease records, October19

The [RT queued-lease repair](../../experiments/rt-live/transfer-alias-20261019-01-analysis.md)
reproduces another descriptor-reuse ownership error in host and KVM controls.
The outgoing record checked only its creator TID,so a same-thread copy could
close the original queued component-view lease. Releasing the original after
reuse then closed an unrelated memfd. A creator-thread check is not unique
ownership of two copied records. Validate the private record's begin address
before release or ACK reads;rebuild/freshly initialize this cold8→16-byte record.
No ordinary component-call instruction or kernel layout changes. Twenty actual
transfer controls and the native/compiled SQLite pair pass;the old run remains
failed despite successful drain/root release. This closes the observed handle
alias bug,not arbitrary alias discovery,mutable VM ownership or full PoCs5/6.

## Same-thread copies also alias the task rollback journal, October19

The [active-journal KVM repair](../../experiments/rt-live/owner-alias-20261019-01-analysis.md)
extends the preceding outgoing-transfer recurrence to the task owner itself.
Its creator-TID-only check accepted a same-thread copy;committing that copy
closed the original rollback pin. After real fd reuse,the original restore
attempted to select an unrelated memfd and failed EINVAL. Bind the initialized
private owner address before journal/descriptor operations;publish a prepared
cooperative owner once at its final address. Rebuild/freshly initialize the
private20→32-byte owner;do not treat this as live migration. Four active journals
pass28 copy/original/stale-copy controls in KVM and the separate-native SQLite
pair passes. The diagnostic pair remains failed. This fixes accidental journal
copies,not arbitrary address reuse,shared-write inversion or full PoCs5/6.
