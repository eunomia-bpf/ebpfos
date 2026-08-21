# Retired split-graph checkpoint seal result

Date: 2026-08-21

## Scope and claim

This slice implements only the fail-closed `SEAL` half of the cold component-
graph restart model.  It does not implement `RESTORE`.  A retired, synchronized
reader/writer graph can now export one canonical writer image, prove the reader
refines that exact image at the same frontier, copy a versioned integrity-bound
checkpoint to the trusted controller, and atomically enter a provider-free
dormant state.

The inode, route identity, graph epoch, open file descriptions, abstract bytes,
frontiers, sequence counters, and frozen E4 lineage-use witness survive the
transition.  Both role bindings are detached at the seal linearization point.
All five already-open workload file descriptors then return `ESHUTDOWN`; they
cannot wait forever, run either role, resurrect E4, or fall back to tmpfs.

This is a component-graph stop within one live boot.  It is not machine-reboot
persistence, hostile checkpoint storage, cross-boot rollback protection, or a
whole-OS replacement claim.

## Runtime correspondence

The kernel-private `0x3a` checkpoint ioctl carries a fixed 300-byte packed,
little-endian v1 manifest and a separately addressed image.  The manifest binds:

- checkpoint, stable route, source graph epoch, and restore-generation identity;
- logical provider lineage, runtime schema, and split transition;
- synchronized role frontier, visible size, last sequence, and the frozen
  lineage-acquisition count;
- the E4 policy generation, policy digest, and content digest retained as
  non-executable provenance at original split publication;
- immutable reader and writer content digests; and
- `image_sha256` plus
  `SHA256("eBPFOS-split-checkpoint-v1" || zero-record-digest manifest || image)`.

`SEAL` uses the established global publish-gate, route-operation-lock, then
admission-lock order.  It changes `BPF_OPEN` to `DRAINING`, wakes and drains all
acquired calls, revalidates the retired split graph, exports the complete writer
image, and validates the reader against the same bytes.  It copies the image
first and the manifest-bearing reply last.  Only after successful copyout does
it store the manifest, detach both role bindings, mark the route checkpointed,
and retain `DRAINING` as the durable closed gate.  No fallible operation follows
that publication.

The application admission path tests the checkpoint bit before resolving graph
bindings and returns `ESHUTDOWN`.  Existing waiters include the checkpoint bit
in their wake predicate, so dormancy does not strand a call on the formerly
transient `DRAINING` gate.  A failed allocation, export, validation, or copyout
restores `BPF_OPEN` with both bindings live.  A copied record is inert until its
matching route publishes the checkpoint ID.

This implements the model's `AcquireRole`/`CompleteRole` drain and
`SealCheckpoint` transition.  `checkpointed` is the runtime `routeOpen = FALSE`
and `roleLive = FALSE` witness.  The SHA-256 commitments and retained signed
content identities strengthen the model's exact checkpoint image with a
concrete record correspondence; they do not replace provider validation or
signed admission.

## Validation

The focused gates passed before KVM:

- signed and unsigned streaming-test syntax with `-Wall -Wextra -Werror`;
- incremental compilation of `kernel/ebpfos/file.o` and `core.o`;
- strict kernel `checkpatch.pl`: zero errors, warnings, or checks across the
  kernel patch;
- `make file-graph-check`;
- the 47-test component-generator suite;
- offline admission-loader mutants and the admission shell gate;
- the formal static contract gate; and
- canonical `ProviderSplit.tla`: 5,983 generated states, 2,796 distinct states,
  depth 15, and no error.

Dirty-tree preflight `split-checkpoint-seal-preflight-20260821a` completed with
exit code zero.  Its purpose was diagnosis, not final evidence.  It forced image
copyout to address `1`, required `EFAULT`, then completed a real read through the
same role graph before retrying.  The burned checkpoint ID made the successful
checkpoint ID `2`, proving the failed copy was not silently published.

After the kernel and parent code commits were pushed and both worktrees and
remote-tracking refs matched, the canonical committed-tree gate ran as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-checkpoint-seal-committed-20260821a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a \
  kvm-test
```

Raw evidence is preserved at
`results/split-checkpoint-seal-committed-20260821a/`.  It records parent commit
`7839a66972c6dd94e73d61291a177dc694cb9af8`, kernel commit
`1a0622eb4f3fcbd96f84b3f5d5045f31ee0f946a`, Linux release
`7.1.8-g1a0622eb4f3f`, clean source and kernel worktrees, exit code zero, and:

- kernel image SHA-256
  `c04974cd942fe2301e07ffebdaf37b1607767c80d563baaa4e2ffb58455ab0e5`;
- initramfs SHA-256
  `c4fdbb55d8cccf5e747802dda8303ecaef145f65fc14ad458392ea43e76d69f7`.

The decisive new marker was:

```text
EBPFOS_SPLIT_CHECKPOINT_SEAL_PASS checkpoint=2 source_epoch=3 restore_generation=0 frontier=16395 last_sequence=16397 bytes=18350560 image_sha256=9372cf96d1e5ea34826f73ab06c0fabbdf1c199c916f94f9ff03cb94d8ed8a11 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 roles_destroyed=ENOENT e4_remains=ENOENT open_fds_closed=5 copyout_rollback=1 abstract_state_exact=1 authority_preserved=1
```

The guest independently reconstructed all 18,350,560 bytes, recomputed both
SHA-256 commitments, matched the retained E4 and role identities, observed
`ESHUTDOWN` on the read/O_APPEND descriptor and four independent writer OFDs,
closed the controller's role admission/program/map descriptors, and waited for
all four BPF IDs to return `ENOENT`.  A subsequent read still returned
`ESHUTDOWN`.  E4 program/map IDs remained `ENOENT`, all earlier split and
recovery markers passed, the E3 forensic marker was present, and
`EBPFOS_TEST_PASS` completed.  The independent TSC instability warning recurred
without a missing oracle or fatal guest warning.

## Boundary and next step

The route is intentionally unusable after this slice.  The private ABI reserves
`RESTORE`, but the kernel returns `EOPNOTSUPP`; no code imports a checkpoint or
reopens the gate.  The checkpoint lives only in controller memory, SHA-256 gives
integrity rather than authorship, and an external monotonic store is still
required for cross-boot anti-rollback.  A process deliberately retaining a BPF
descriptor can delay global ID destruction, although it cannot make the dormant
route execute that provider.

The next vertical slice is `RESTORE` against this exact dormant state.  Copy and
verify the complete record before touching provider maps; claim a fresh signed
reader/writer sibling pair with the retained content identities and no E4
predecessor resurrection; import and fully validate both fresh maps; copy the
success reply before publication; then consume the checkpoint once and publish
both roles at graph epoch four and restore generation one.  The KVM oracle must
first reject truncated, corrupt, mixed, stale-ID, and swapped-role attempts while
remaining `ESHUTDOWN`, then require exact full-file read, append, writer-ahead
fault, reader-only repair, fresh role IDs, frozen lineage counters, and zero
calls into E4 or native Linux after the gate reopens.
