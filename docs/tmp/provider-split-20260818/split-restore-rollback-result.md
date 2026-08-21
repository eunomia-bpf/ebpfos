# Retired split-graph restore rollback result

Date: 2026-08-21

## Scope and claim

This slice closes the resource-cleanup and retry obligation left by cold split
restore.  Two deterministic post-claim failures now prove that restore can
mutate one fresh role map, or prepare and copy out a complete success reply,
without publishing either role or consuming the checkpoint.  In both cases
the signed reader/writer grants become permanently burned, the dormant route
and abstract file remain unchanged, all five application file descriptions
continue to fail closed, and every failed program and map ID disappears after
the controller closes its descriptors.  A third fresh pair then restores the
same checkpoint successfully.

This is runtime evidence for rollback of a claimed and privately mutated
component graph.  It is not a general fault-injection framework, machine-reboot
persistence, a state-schema upgrade, or whole-OS replacement.

## Runtime correspondence

The private checkpoint request now accepts either of two one-bit failpoint
flags.  Unknown or combined flags are rejected, seal never accepts them, and
restore accepts them only when both signed role descriptors carry
`EBPFOS_COMPONENT_F_TEST_ONLY`.  Production role pairs therefore cannot enter
either branch.

The first cut is inside candidate preparation, immediately after the reader
map's complete import and before candidate validation or any writer import.
The second cut is after both maps have been imported and validated, identities
and the proposed epoch have been filled, and the complete success reply has
been copied to userspace, but before the final admission revalidation,
grant consumption, or route publication.

Both cuts return `ECANCELED` through the existing common exit.  Because the
pair was already claimed, that exit burns both staged grants under the global
admission gate, drops the proposed graph and both binding references, and
leaves the checkpointed route untouched.  This is a concrete correspondence
for the replacement rule:

```text
claimed && private_mutation && !publish
    => burn(reader, writer)
       /\ route' = route
       /\ abstract_file' = abstract_file
       /\ checkpoint' = checkpoint
       /\ gate' = DRAINING
```

Publication remains the only epoch linearization.  Neither failpoint advances
the graph epoch or restore generation, opens the call gate, installs a partial
graph, changes authority, or resurrects the E4/native implementations.

## KVM oracle

The signed guest uses three distinct fresh reader/writer pairs after the five
existing pre-claim negative controls.

1. It snapshots both fresh metadata elements and triggers the first cut.  The
   reader map must contain the exact 18,350,560-byte checkpoint image, the
   writer metadata must remain byte-for-byte initial, and both grants must be
   `BURNED`.
2. It issues a parent read, parent append, and append on each of four independent
   worker OFDs.  Every operation must return `ESHUTDOWN`; identity, epoch,
   visible bytes, sequence, successful-call counters, native-body counters,
   schema, and retained audit state must remain exact.
3. It closes all six failed-pair descriptors and requires all four program/map
   IDs to reach `ENOENT`, then repeats the fail-closed and abstract-state oracle.
4. A second pair triggers the reply-copyout cut.  The copied proposal must name
   both fresh BPF identities, epoch four, restore generation one, and an open
   proposed gate.  Both private maps must contain the exact checkpoint, while
   the actual route remains dormant and both grants are `BURNED`.
5. It closes that pair, requires its four BPF IDs to reach `ENOENT`, repeats the
   dormant oracle, and restores checkpoint two with a third pair.  The existing
   full-read, new-append, writer-ahead fault, reader-only repair, retired-lineage,
   native-body, and E4-extinction oracles then run unchanged.

The canonical marker is:

```text
EBPFOS_SPLIT_RESTORE_ROLLBACK_PASS checkpoint=2 after_reader_import=ECANCELED after_reply_copyout=ECANCELED burned_pairs=2 reader_imported=1 writer_untouched=1 reply_prepared=1 open_fds_closed=5 failed_ids_destroyed=8 checkpoint_reused=1 abstract_state_exact=1 native_delta=0 authority_preserved=1
```

`scripts/run-qemu.sh` now makes absence of this marker a hard fault-test
failure.

## Validation and preserved evidence

Focused validation passed:

- signed and unsigned streaming-test syntax with `-Wall -Wextra -Werror`;
- incremental compilation of `kernel/ebpfos/file.o`;
- strict kernel `checkpatch.pl`: zero errors, warnings, or checks across the
  96-line kernel patch;
- `make file-graph-check` and the formal static gate;
- the 47-test component-generator suite, admission-loader offline mutants, and
  the admission shell gate; and
- `make formal-check`: `EpochReplace` 4,219/2,620 states at depth 20,
  `Streaming` 3,453/2,025 at depth 22, `Recovery` 50,628/26,052 at depth 27,
  and `ProviderSplit` 5,983/2,796 at depth 15.

Two diagnostic preflights are preserved as hard failures.  Runs
`split-restore-rollback-preflight-20260821a` and `...21b` reached the new
rollback path but the guest exited before its pass markers because the first
version of the dormant helper incorrectly required retained migration audit
fields to be zero.  The instrumented second run showed every before/after
field equal, including the legitimate retained transaction/provider witness
`3/5`; the oracle was corrected to require equality.  Passing dirty-tree run
`...21c` exercised both cuts.  Review then moved the first cut from after
candidate validation to immediately after import; passing pre-commit run
`split-restore-rollback-precommit-20260821a` exercised that exact boundary.

Kernel commit `a693103ad6320082ca8cfa09713c90ad14f838a7` and parent test
commit `701ae539f85ae54d23da1fb31142ca8d3b015763` were pushed before the
canonical clean-tree run:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-restore-rollback-committed-20260821a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a \
  kvm-test
```

Raw evidence is preserved under
`results/split-restore-rollback-committed-20260821a/`.  It records clean source
and kernel worktrees, Linux release `7.1.8-ga693103ad632`, exit code zero,
kernel image SHA-256
`91e85412ae24b14e2022ac381a308c40b1d5d34b21f4ae55250092421a137cd5`,
and initramfs SHA-256
`2b3278b873bbc8e15b1708e2442b4e96bc539f861d4cd62ee9dee294e405373c`.

The final restore used fresh program/map IDs 10/10 and 11/11, read the exact
checkpoint, repaired the post-restore writer-ahead fault exactly once, kept
the retired lineage and native body counters frozen, observed the historical
E3 forensic marker, and completed `EBPFOS_TEST_PASS`.  The independent
TSC/watchdog instability warning recurred without a missing marker or guest
failure.

## Boundary and next step

The two failures are deterministic test-only cuts, not allocator, verifier,
or hostile userspace faults.  The checkpoint is still an in-boot,
controller-authored integrity record with no durable storage, external
authorship, confidentiality, or cross-boot monotonic counter.  Restore still
requires the checkpointed reader and writer content digests, so it proves
fresh instances and complete rollback, not an implementation or schema
transition.

The next narrow obligation is a signed digest-changing restore through a
generated state adapter.  First extend `ProviderSplit` with an adapter identity
and a `RestoreTransition` action whose only observable step is the existing
atomic graph publication and whose premise is
`alpha_old(checkpoint) = alpha_new(mu(checkpoint))`.  Then generate and sign one
bounded adapter plus a new reader/writer pair with different content digests;
reject a wrong adapter digest, wrong target schema, and authority-amplifying
target before either map is mutated, and require the positive KVM path to
preserve the same inode/OFDs, bytes, sequence, epoch linearization, rollback,
and zero calls into the retired lineage/native bodies.
