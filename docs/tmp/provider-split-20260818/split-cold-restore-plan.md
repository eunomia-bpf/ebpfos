# Retired split-graph cold restore gate

Date: 2026-08-18

## Decision and scope

The next gate is a cold **component-graph** restart, not a host reboot.  After
E4 lineage retirement, seal the complete split graph and state into a
versioned userspace checkpoint, destroy both live role implementations, and
restore the same abstract file into fresh signed reader and writer instances.
The inode, route, application file descriptors, and kernel stay live, but no
provider code or provider map remains reachable from the route.  After the
controller closes its known descriptors, the old BPF IDs must also disappear.

Use one additional kernel-private experiment ioctl with `SEAL` and `RESTORE`
operations.  Do not add a public UAPI, filesystem format, daemon, or general
checkpoint framework.  Reuse the existing full writer export, reader
validation, candidate import, signed sibling-pair admission, and global
publish gate.

This gate deliberately does not claim machine-reboot persistence, revocation
from a process that deliberately retains a duplicate BPF descriptor, hostile
checkpoint authorship protection, confidentiality, TPM-backed anti-rollback,
policy rotation, or restoration into a different inode.  The caller is the
existing trusted `CAP_SYS_ADMIN` controller.  SHA-256 detects truncation,
corruption, and mixed metadata/state; signed admissions and full provider
validation remain the authority and semantic boundaries.

## Versioned checkpoint

Define a fixed little-endian private `v1` manifest.  Its canonical fields are:

```text
magic, format_version, manifest_size
checkpoint_id, route_id, source_graph_epoch, restore_generation
provider_lineage_id, schema_hash, transition_id
frontier, visible_size, last_sequence
lineage_acquires_at_retire
lineage_policy_generation, lineage_policy_digest, lineage_content_digest
reader_content_digest, writer_content_digest
image_sha256, record_sha256
```

The image is the full canonical writer export at `frontier`; it is supplied in
a separate userspace buffer.  `record_sha256` is:

```text
SHA256("eBPFOS-split-checkpoint-v1" ||
       manifest with record_sha256 zeroed || image)
```

The route retains the checkpoint ID and the same immutable identity fields
while dormant.  A manifest is accepted only by that exact route in its exact
checkpointed generation.  A successful restore increments the graph epoch and
restore generation, preventing the same manifest from being replayed within
the boot.  Real cross-boot rollback protection requires an external monotonic
store and is outside this slice.

At original split publication, retain the E4 policy/content lineage tuple and
the reader/writer content digests as immutable route metadata.  Retirement
already proves that the live E4 binding, program, map, and lease are gone; the
tuple is non-executable provenance only.  Fresh role admissions must have the
same signed content digests as the checkpointed roles, the exact reader/writer
uses, the same sibling implementation contract, and the current policy.

## Seal linearization

The precondition is a retired, repair-capable split graph:

```text
route = active
gate = BPF_OPEN
lineage_retired = true
checkpointed = false
publish_frontier <= reader_frontier = writer_frontier <= last_sequence
alpha(reader, frontier) = alpha(writer, frontier)
repair_pending = false
replay_fault_armed = false
```

Use the established order: admission publish gate, route `op_lock`, then
route `admission_lock`.

1. Validate exact route, graph epoch, frontier, manifest version, and buffer
   capacity.  Change `BPF_OPEN` to `DRAINING` and wait for
   `acquired_calls == 0`.
2. Revalidate every premise.  Export the full writer image and validate the
   full reader image at the same frontier.  Equal counters alone never permit
   a checkpoint.
3. Hash the canonical manifest and image.  Copy the image first and the
   complete manifest last.  Any allocation, export, validation, hash, or
   copyout failure restores `BPF_OPEN` and retains both live roles.
4. Revalidate after copyout.  Set `checkpointed = true`, retain the exact
   checkpoint identity, keep the gate closed, and atomically detach the reader
   and writer bindings.  No fallible operation follows this semantic step.
5. Outside the locks, release both detached bindings.  Calls during the
   checkpointed interval fail closed with `ESHUTDOWN`; they cannot fall back to
   E4 or native Linux.

The copied checkpoint may exist briefly before the detach linearizes.  Such a
copy is harmless: restore requires the route's matching checkpointed ID, so a
copyout followed by a failed or interrupted seal cannot be replayed.

## Restore linearization

`RESTORE` receives the manifest, image, and two fresh signed admission FDs.

1. Copy the complete record into kernel memory and verify magic, version,
   sizes, SHA-256, exact dormant route/checkpoint identity, source epoch,
   frontier, schema, transition, retired-lineage witness, and role content
   digests before touching either role map.
2. Validate and atomically claim a fresh reader/writer sibling pair against
   the retained checkpoint identity.  Swapped roles, duplicate grants,
   changed content, stale policy, or any predecessor resurrection fails.
3. Allocate fresh provider IDs and a split graph at
   `restore_epoch = source_graph_epoch + 1`.  Import the same image into both
   fresh maps with that epoch, then fully validate both candidates.
4. Revalidate the dormant route and checkpoint digest.  Prepare the success
   reply and copy it to userspace before publication.  Copyout failure burns
   the mutated pair and leaves the route checkpointed.
5. Consume both grants and publish the graph, bindings, fresh provider IDs,
   incremented epoch, and incremented restore generation in one locked step.
   Preserve route ID, logical provider lineage ID, schema, bytes, call
   counters, last sequence, synchronized frontiers, and the frozen lineage-use
   counter.  Set `lineage_retired = true`, clear `checkpointed`, and reopen
   `BPF_OPEN`.

Any restore failure leaves the route closed and the checkpoint reusable with
a new clean pair.  A pair whose maps were mutated by an attempted import is
burned.  A successful checkpoint ID is one-shot; reuse returns `ESTALE` or
`EALREADY` without changing state.

## Formal and runtime oracles

Extend `ProviderSplit.tla` with `checkpointed`, `checkpointId`,
`restoreGeneration`, `roleLive`, `checkpointImage`, and actions
`SealCheckpoint` and `RestorePair`.  Mandatory properties are:

```text
CheckpointClosesCalls
NoProviderLiveWhileCheckpointed
NoE4Resurrection
RestorePreservesAbstractState
RestoreUsesFreshRoleInstances
CheckpointOneShot
CorruptOrMixedRestoreIsAtomic
```

Add mutants that detach before drain, seal unequal role images, reopen while
checkpointed, restore only one role, reuse an old checkpoint, resurrect E4,
or publish before full candidate validation.  Every mutant must be caught by
the canonical formal gate.

The signed KVM oracle runs after lineage retirement and its second repair:

1. Seal a checkpoint at the synchronized frontier.  Require a valid SHA-256
   record and exact immutable identities.
2. Require reads and appends to fail `ESHUTDOWN`.  Close all original role
   admission/program/map FDs and require every old role BPF ID to reach
   `ENOENT`; E4 IDs must remain `ENOENT`.
3. Try a truncated image, one flipped byte, a mixed manifest/image, swapped
   roles, and stale checkpoint ID.  Require deterministic rejection, no call
   reopening, unchanged checkpoint identity, and no partially published role.
4. Restore from the exact record using fresh signed role instances.  Require a
   new graph epoch and provider IDs, exact bytes and frontiers, frozen lineage
   counters, `lineage_retired = 1`, and zero active E4 program/map IDs.
5. Read the full file, append once, inject the existing writer-ahead replay
   fault, repair the new reader from the new writer, and read the repaired
   tail.  This proves dispatch and repair survived destruction of every
   pre-checkpoint provider instance.

The positive marker reports checkpoint ID, source/restore epochs, restore
generation, frontier, bytes, image SHA-256, old role IDs destroyed, new role
IDs, exact-once repair, and `post_restore_lineage_delta=0`.  Acceptance remains
the canonical clean-tree `make kvm-test` plus all earlier markers.
