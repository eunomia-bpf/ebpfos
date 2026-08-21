# Signed split state-adapter seal result

Date: 2026-08-21

## Scope and claim

This slice closes the pre-publication admission obligation for the generated
`split-v1-to-v2` state adapter.  The component compiler now emits a fixed
640-byte little-endian record, the package loader snapshots that record and
its detached signature, and the kernel verifies the record, signature, active
policy, exact fresh source grants, target role identities, bounded program,
refinement declaration, and migrate-only authority before returning an
immutable adapter FD.

This is a signed authority-sealing result.  The adapter is not executed, no
target map is allocated or imported, no checkpoint restore consumes the FD,
and no route or epoch changes.  The existing KVM workload still proves its
application continuity, rollback, exact state, authority, and retired-body
properties independently; those properties are not evidence that the new
adapter has performed a schema-changing restore.  This is not whole-OS
replacement.

## Model correspondence

The modeled adapter premise is now represented by a kernel-owned immutable
object:

```text
sealed_adapter =
  signed(record)
  /\ active_policy(record.policy)
  /\ fresh(source_reader, source_writer)
  /\ source_identity = record.source
  /\ authority(record) = {file.migrate}
  /\ target_roles = record.target
  /\ AlphaV1(input) = AlphaV2(BoundedCopy(input))
```

`SEAL` performs all fallible validation before installing the anon-inode FD.
It does not consume either source grant.  The FD snapshots the fixed record
and its domain-separated content digest, exposes no mutation operation, and
becomes `STALE` through `INFO` when its signed policy identity is no longer
active.  Therefore sealing is an abstract stutter: stable object identity,
application-visible state, dispatch, and graph epoch are unchanged.

The record carries capability mask 4, exactly `file.migrate`, and effect mask
51.  Its target reader role is read/migrate and its target writer role is
append/migrate; recomputing either role digest is part of kernel admission.
The single program is a 32 MiB-bounded `copy-input` operation with source and
target offset zero.  The declared source and target abstractions are both
visible-bytes v1.  These checks prevent authority amplification and constrain
the future refinement obligation, but do not yet discharge it by execution.

## Fixed wire and loader boundary

UAPI version 10 defines fixed sizes for the 96-byte role, 56-byte program, and
640-byte adapter record plus `EBPFOS_IOC_STATE_ADAPTER_SEAL` and
`EBPFOS_IOC_STATE_ADAPTER_INFO`.  Kernel static assertions pin the record
layout and security-sensitive offsets.  The loader independently pins the
record and ioctl sizes, requires the one known package inventory entry,
recomputes all record, program, content, payload, and target-role hashes, and
duplicates the source admission FDs before constructing the seal request.

The signed public package artifacts are:

- content digest
  `c1156ef0cc4d4d2ee70946d76692a52655d593ba70edc3c619c0ebf9995adcb2`;
- record SHA-256
  `f03df1892da6ec128eee74401801602233c7ed9b15cbe4027aabdc6918ccfafb`;
- signing-payload SHA-256
  `2230b3971e2024b81381ad49109f2eee0c2dd9d3d7e38f92af98340ac52b19df`;
- detached-signature SHA-256
  `9cf307a0e8e95c8f58725080804893e6a056c00715c6905da0e5b8728a6a63ba`;
  and
- bounded-program SHA-256
  `3021745cac2771fb6243b3fea14964cb876a5bb4c5610b7f72a9842057ad537d`.

The package and preserved initramfs inventories contain no private path or
private-key marker.  The signing key remains only under ignored build state.

## Fail-closed mutation oracle

The guest computes a full SHA-256 over every key and exact raw value in both
dormant source maps before sealing.  It then submits three exact mutants:

- wrong program digest returns `EBADMSG`;
- wrong target schema returns `EPROTO`; and
- an authority-amplifying reader capability returns `EACCES`.

After every mutant and after the positive seal, the guest hashes both complete
maps again.  Both grants remain `FRESH`, no map byte changes, and no admission
state is consumed.  Positive sealing returns a state-1 immutable FD whose
record and kernel-computed identities match the package snapshot.  The
canonical marker records the combined oracle:

```text
EBPFOS_STATE_ADAPTER_SEAL_PASS content=c1156ef0cc4d4d2ee70946d76692a52655d593ba70edc3c619c0ebf9995adcb2 source_schema=eee4a07cb179aee4 target_schema=303244deb5c78866 program=3021745cac2771fb6243b3fea14964cb876a5bb4c5610b7f72a9842057ad537d wrong_digest=EBADMSG wrong_schema=EPROTO authority=EACCES maps_mutated=0 source_states=1,1 adapter_state=1
```

## Focused and formal validation

Focused validation passed:

- the exact static signed guest build with `-Wall -Wextra -Werror`;
- the 49-test component-generator suite, including parity between all five
  kernel-pinned SHA-256 identity arrays and the generated runtime contract;
- the admission loader's UAPI and offline mutation gate;
- the admission shell gate;
- touched kernel object compilation;
- `make file-graph-check`; and
- `git diff --check`.

`make formal-check` also passed unchanged: `EpochReplace` explored
4,219/2,620 states at depth 20, `StreamingCatchup` 3,453/2,025 at depth 22,
`RecoveryAdmission` 50,628/26,052 at depth 27, and `ProviderSplit`
66,531/30,500 at depth 20.  This slice selects an existing modeled
pre-publication obligation; it does not add an adapter-execution transition to
the model.

## Failed evidence retained

The first clean committed canonical run,
`results/state-adapter-seal-committed-20260821a/`, is retained as a hard
failure.  Generation-1 policy activation returned `EKEYREJECTED`, so the
adapter, workload, and historical E3 oracle never ran.  The new kernel ABI
hash exposed a stale hard-coded native contract digest.  Kernel commit
`083ea5e725c7c42071e11b17fdffcb85f592c7f0` synchronized that identity, and
parent commit `9243557a80813bc28fa0070d9ae0af17737bbf18` added the 49th
generator test so every pinned kernel identity is compared with the generated
contract.

The next clean run, `results/state-adapter-seal-final-20260821a/`, reached the
new adapter marker, E3 forensic marker, all restore and retirement markers,
and `EBPFOS_TEST_PASS`, but the runner correctly recorded a failure.  A kernel
stack-depth diagnostic was serialized into the middle of the long userspace
split-repair marker, leaving the exact required token absent.  Commit
`6fc2bd82a53097dc06aad442d4ccd422f3b01d77` emits that detailed record as one
atomic `/dev/kmsg` write and fails the workload if evidence publication fails.
Neither failed directory is used as completion evidence.

## Canonical KVM evidence

With both worktrees clean and equal to their remote-tracking revisions, the
passing command was:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=state-adapter-seal-final-20260821b \
  make KERNEL_OUT=.build/kernel-x86_64-fault-state-adapter-seal-final-20260821a \
  kvm-test
```

Raw evidence is preserved under
`results/state-adapter-seal-final-20260821b/`.  `status.json` records
`completed` with exit code zero.  `source.json` records clean parent revision
`6fc2bd82a53097dc06aad442d4ccd422f3b01d77`; `kernel.json` records clean
kernel revision `083ea5e725c7c42071e11b17fdffcb85f592c7f0` and Linux release
`7.1.8-g083ea5e725c7`.  The kernel image SHA-256 is
`2d1fd125b7f1e8c21afac8310748024e9780bef77e78064506f0f5584d56f0dc` and
the initramfs SHA-256 is
`a9e483c81569b54f490704be866a8a64406c0ebc9990be4c46d8807c2f7fae73`.
The raw stdout SHA-256 is
`c9e5afe6e605bd0e91dc6dd36664819689907f5c3ea41201fb7828280a37c4e5`;
stderr is empty.

The guest detected real KVM.  The atomic split-repair record was intact.
Rollback and restore reported `abstract_state_exact=1`,
`authority_preserved=1`, and `native_delta=0`; restored dispatch reported
`full_read_exact=1`, `exact_once_repair=1`, and no retired-lineage delta.  The
historical E3 forensic marker was present with
`marker=334e55524f534642`, `marker_observed=1`, and
`fault_attempt_commits=0`.  E4 and retirement both reported
`native_body_delta=0`, followed by `EBPFOS_TEST_PASS`.  The independent
TSC/watchdog instability warning recurred, but no required marker was absent
and no guest failure marker appeared.

## Boundary and next step

The sealed FD is dormant proof-carrying authority, not a component instance.
There is no target component artifact or fresh target grant bound to either
role digest, no adapter interpreter on the checkpoint path, no validation of
converted target maps, and no rollback cut after conversion.  Consequently
this result cannot claim the model's runtime correspondence for `mu` or a
digest-changing restore.

The next narrow obligation is to generate and seal fresh v2 reader/writer
components for the recorded target roles, then pass their grants and the
adapter FD to the private checkpoint restore path.  Restore must execute the
bounded copy into fresh private target maps, validate
`AlphaV1(input) = AlphaV2(output)`, and destroy every candidate on a
deterministic post-conversion failure.  Only one final reversible graph
publication may consume the grants and linearize the epoch.  The KVM oracle
must retain the inode and open file descriptions, prove exact bytes and
sequence, preserve authority, and show zero calls into both the retired
lineage and native Linux bodies after publication.
