# Retired split-graph checkpoint restore result

Date: 2026-08-21

## Scope and claim

This slice completes the in-boot cold restart of the retired reader/writer
component graph.  A sealed route with no executable provider now accepts one
integrity-bound checkpoint and a fresh signed reader/writer admission pair,
imports the exact abstract file image into both new role maps, validates both
implementations, and publishes them together at the next graph epoch.  The
inode, route identity, logical provider lineage, already-open file
descriptions, application-visible bytes, sequence state, call counters, and
retired-lineage witness remain stable.

This is stronger than attachment or hook coverage: every pre-checkpoint role
program and map is gone, the old E4 implementation remains gone, the restored
roles service a complete read and new appends, reader-only recovery works after
a writer-committed fault, and the covered path records no call into E4 or the
native Linux file bodies.  It is still one append/read workload on one tmpfs
object within one live kernel, not whole-OS replacement or machine-reboot
persistence.

## Runtime correspondence

The private checkpoint request is 448 bytes.  `SEAL` now reports its graph
epoch and restore generation; `RESTORE` consumes the same fixed 300-byte,
little-endian v1 manifest and separately addressed image documented in the
seal result.

Before a provider map is touched, restore:

- validates magic, format version, manifest size, image capacity and address
  separation;
- copies the complete image into kernel memory and recomputes both the image
  SHA-256 and domain-separated record SHA-256;
- requires the exact dormant route, checkpoint ID, source epoch, frontier,
  visible size, sequence, schema, transition, logical lineage, and frozen
  lineage-acquisition count; and
- re-binds the retained E4 policy/content tuple and both role content digests
  to the sealed manifest.

Under the global admission publish gate and route operation lock, the kernel
then atomically claims two distinct fresh grants.  Their uses must be exactly
reader and writer, their immutable content digests must match the sealed roles,
and both signed descriptors must name the retained E4 policy/content
predecessor and split transition.  Current-policy and exclusive frozen-map
ownership checks are repeated before publication.  A swapped pair returns
`EPROTOTYPE`; stale or mixed identity returns `ESTALE` or `EXDEV`.

The route remains `DRAINING`, checkpointed, and provider-free while both fresh
maps import the same image at `source_epoch + 1` and the existing full candidate
validator reads it back.  The success reply is copied before publication.  The
final locked linearization revalidates route and pair, consumes both grants,
and publishes one immutable split graph with fresh provider IDs and both
bindings.  It increments graph epoch and restore generation together, clears
the checkpoint and pending replay record, and changes the gate to `BPF_OPEN`.
No fallible operation follows that step.

Failures before claim leave the pair fresh.  Failures after claim burn both
potentially mutated grants while the route stays dormant, so a clean pair may
retry the same checkpoint.  Successful publication makes the checkpoint
one-shot; replay returns `ESTALE`.  The KVM negative controls below directly
exercise the pre-claim rollback cases and successful one-shot consumption.
Post-import allocation, validation, and reply-copy rollback are implemented
but do not yet have a deterministic guest failpoint oracle.

This corresponds to the model's `RejectInvalidRestore`, `RestorePairImage`,
and ordinary post-restore append/reader-repair actions.  Restore itself is an
abstract stutter: the application-visible object does not change.  Publication
is the single epoch linearization; no call can acquire either half of a mixed
graph because the durable closed gate is reopened only with the complete graph.

## Validation

Focused validation passed:

- signed streaming-test syntax with `-Wall -Wextra -Werror`;
- incremental compilation of `kernel/ebpfos/file.o` and `admission.o`;
- strict kernel `checkpatch.pl`: zero errors, warnings, or checks across 571
  patch lines;
- `make file-graph-check`;
- the 47-test component-generator suite;
- offline admission-loader mutants and the admission shell gate;
- the formal static contract gate; and
- the complete `make formal-check` gate: `EpochReplace` 4,219/2,620 states at
  depth 20, `Streaming` 3,453/2,025 at depth 22, `Recovery` 50,628/26,052 at
  depth 27, and `ProviderSplit` 5,983/2,796 at depth 15, with every configured
  mutant caught.

The first guest preflight,
`split-checkpoint-restore-preflight-20260821b`, is preserved as a hard failure.
The restore marker was absent because the new test attempted to construct a
fixed-width record with a two-digit writer label.  Correcting the test data to
the declared one-digit format produced passing dirty-tree preflight
`split-checkpoint-restore-preflight-20260821c`.  A further code audit tightened
null-binding, retained-digest, and empty-pending-record checks; hardened
pre-commit run `split-checkpoint-restore-precommit-20260821a` also passed.

After kernel commit `8a95697ca30e81d57641d729116a94373c5eb0f3` and parent
implementation commit `aaf8c1a79b3d26bc5d914009bc61206e34ebb932` were pushed,
both worktrees and remote-tracking refs matched.  The canonical gate ran as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-checkpoint-restore-committed-20260821a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a \
  kvm-test
```

Raw evidence is preserved at
`results/split-checkpoint-restore-committed-20260821a/`.  It records clean
source and kernel worktrees, Linux release `7.1.8-g8a95697ca30e`, exit code
zero, kernel image SHA-256
`732c5f7466132ace0656cf472cd181dd56341283cfc5807429ba32182bf9bb7b`, and
initramfs SHA-256
`29b9661bb54432eb7ac362d3d20a84061ec4949f65a3ffe0b4cf9c5235f17ec2`.

The decisive marker was:

```text
EBPFOS_SPLIT_CHECKPOINT_RESTORE_PASS checkpoint=2 source_epoch=3 restored_epoch=4 restore_generation=1 frontier=16400 bytes=18350752 image_sha256=7bc261c1c2b08420b7ba55bde8f6be20867565f15210b1cfbff8882575e1b240 old_roles_destroyed=ENOENT reader_prog=6 reader_map=6 writer_prog=7 writer_map=7 invalid_attempts=5 full_read_exact=1 exact_once_repair=1 post_restore_lineage_delta=0 native_delta=0 e4_remains=ENOENT authority_preserved=1
```

Before positive restore, the guest rejected a truncated image with `ENOSPC`, a
flipped image byte with `EBADMSG`, a self-consistent mixed image/manifest and a
rehashed stale checkpoint ID with `ESTALE`, and swapped roles with
`EPROTOTYPE`.  The route remained `ESHUTDOWN`, its abstract state and counters
were unchanged, and both grants remained fresh.  Positive restore consumed
both grants, used fresh program/map/provider IDs, imported all 18,350,560
checkpoint bytes exactly, and advanced only the graph epoch and restore
generation.  Reuse of checkpoint 2 then returned `ESTALE`.

The guest read the complete restored image, appended through the new roles,
injected a writer-ahead replay fault, observed the reader fence with `EIO`,
repaired only the reader, and read the repaired tail.  The final 18,350,752
bytes and both maps matched exactly.  The retired lineage counter stayed
frozen, native read/write body counters did not move, all old role and E4 BPF
IDs remained `ENOENT`, the historical E3 forensic marker was present, and
`EBPFOS_TEST_PASS` completed.  The independent TSC instability warning
recurred without a missing oracle or guest failure.

## Boundary and next step

The trusted controller and live kernel still anchor object identity.  The
record has integrity but no external authorship, confidentiality, durable
storage, or cross-boot monotonic counter.  Restore deliberately requires the
same reader/writer content identities, so this result proves fresh instances
and provider extinction, not a checkpoint-time implementation or state-schema
upgrade.  It also has no deterministic KVM observation of a failure after one
fresh map has already been mutated.

The next narrow obligation is post-claim rollback.  Add test-only failpoints
immediately after the first map import and after reply preparation/copyout;
require both grants to become burned, the checkpoint ID and dormant route to
remain unchanged, every application FD to remain `ESHUTDOWN`, and every
partially prepared BPF ID to disappear after descriptor close.  A third fresh
pair must then restore the same checkpoint successfully.  Only after this
resource-cleanup and retry oracle passes should restore admit a signed
digest-changing role transition with a generated state adapter.
