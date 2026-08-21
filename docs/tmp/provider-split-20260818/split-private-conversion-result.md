# Split private-conversion RQ1 supporting result

Date: 2026-08-21

## Scope and claim

This slice supplies supporting mechanism-correspondence evidence for RQ1.  It
executes the sealed `split-v1-to-v2` adapter without publishing a component
graph.  A kernel-private, 256-byte experimental ioctl accepts the exact sealed
adapter FD, the active split-v1 file object, and one fresh signed split-v2
reader/writer grant pair.  It changes the route gate to `DRAINING`, drains
acquired calls, snapshots the synchronized 1 KiB source roles, imports that
image through both target BPF programs into private 2 KiB maps, re-exports and
validates both targets, revalidates both source roles, and then reopens the same
graph.

The successful grants are `STAGED`, not consumed.  The active graph pointer,
graph epoch, stable file identity, application-visible state, and operation
counters remain unchanged.  The guest deliberately closes the successful
private pair after checking it and proves that its four BPF program/map IDs
then disappear.  This is not a complete experiment or closure of RQ1.  It is
executable conversion, equivalence, and rollback-mechanism evidence only: the
guest issues no concurrent application I/O during the synchronous conversion,
and the slice proves neither uninterrupted service, atomic publication,
retired-provider extinction, RQ3, nor whole-OS replacement.

## Abstraction function and conversion obligation

For a valid role map `M` with extent size `e`, define:

```text
Alpha_e(M) = (B, F)

B = M.extent[0].bytes[0:used_0]
    || ... || M.extent[n].bytes[0:used_n]
F = M.metadata.last_sequence
```

`Alpha_e` is defined only when the metadata has the expected magic and schema,
a nonzero generation, active phase, and equal logical/imported/target sizes;
each used extent must have the exact logical offset, bounded used length, data
kind, a generation no newer than the metadata, and the checksum of its used
bytes.  Bytes beyond the logical size are not abstract state.

For synchronized source reader and writer maps `Sr` and `Sw`, sealed adapter
`a`, and private targets `Tr` and `Tw`, the runtime obligation is:

```text
Alpha_1024(Sr) = Alpha_1024(Sw) = (B, F)
Mu_a(Sr, Sw) = (Tr, Tw)
Alpha_2048(Tr) = Alpha_2048(Tw) = (B, F)
reply.alpha_size = |B|
reply.alpha_sequence = F
reply.alpha_sha256 = SHA256(B)
```

The kernel captures `B` from the authoritative writer, validates the source
reader byte-for-byte at `F`, and sends deterministic `IMPORT_BEGIN`, bounded
1,024-byte `IMPORT_CHUNK`, and `IMPORT_END` operations to each target program.
It then exports each target and compares its bytes, frontier, and size with the
same snapshot.  The independent guest oracle parses every 2 KiB target extent,
checks the metadata and per-extent constraints above, compares both reconstructed
images with the unmodified application history, requires the complete raw
reader and writer maps to hash identically, and independently computes
`SHA256(B)` for the ioctl reply.  Thus the passing workload mechanically checks
the displayed Alpha equation rather than trusting an attachment or return code.

## Authority, isolation, and rollback

The target pair is claimed atomically only after the adapter, active source
bindings, policy generation and digests, schemas, provider types, role content,
layout, predecessor, and all program/map non-aliasing constraints match.  The
reader retains exactly `file.read | file.migrate` (mask 5), and the writer
retains exactly `file.append | file.migrate` (mask 6); the roles never acquire
their union.  Test failpoints are accepted only for test-policy routes and
test-policy target bindings.

Four fresh target pairs exercise the lifecycle:

1. after the first reader import chunk, `ECANCELED` returns with raw reader
   metadata at `phase=IMPORTING`, `imported=1024`, generation 2, the exact
   changed first extent, and all later keys zero; the complete writer map is
   still virgin;
2. an `mmap` request page is populated and changed to `PROT_READ`, so
   `copy_from_user` succeeds, both target conversions reach exact Alpha, and
   the final `copy_to_user` returns `EFAULT`;
3. after a complete reader conversion and the first writer import chunk,
   `ECANCELED` returns with exact reader Alpha and raw writer metadata at
   `phase=IMPORTING`, `imported=1024`, the exact changed first extent, and all
   later writer keys zero; and
4. full reader and writer conversion leaves both grants `STAGED` while their
   equivalence is inspected.

On any ioctl failure, the kernel burns both grants and therefore removes their
publication authority.  It releases its target references and reopens the
original route only if its graph and source bindings are still the ones
captured by the transaction.  It does **not** destroy the concrete target
programs, maps, or images while the harness still owns their FDs: the guest
deliberately reads those raw maps after failure and observes `BURNED,BURNED`
while all program/map FDs remain open.

For each failed attempt the guest then hashes both complete source maps before
and after, compares the route/provider/epoch, schema, visible size, sequence,
read/write counters, route state, and stable file identity, and queries the
split control path to require the original `BPF_OPEN` gate and synchronized
frontier.  Only after those checks does the harness explicitly close the
admission, program, and map FDs and wait for all four captured BPF IDs to return
`ENOENT`.  The three failures therefore burn three grant pairs and, after user
close, retire 12 failed-candidate IDs.  The successful pair proves
`STAGED,STAGED`, exact Alpha equivalence, and no source or graph mutation before
the harness deliberately closes it; its four IDs then retire as well.  No
target grant reaches `CONSUMED` in this slice.

## Formal and focused validation

The corresponding `ProviderSplit` model separates private conversion from
publication.  TLC 2.19 exhaustively checked `AbstractTraceSpec` and all 31
invariants over 271,011 generated and 119,716 distinct states at depth 23.
Coverage exercised both partial rollback and successful private conversion.
The dedicated witness burned a reader-partial pair and a writer-partial pair,
then reached exact Alpha equivalence on a staged third pair with the graph epoch
unchanged after 2,202 generated and 1,313 distinct states.  All six witnesses
and all 24 premise-removal mutants passed their expected gates.  `make
formal-check` also completed the other three canonical models.

Focused runtime validation passed:

- the signed guest compiled statically with `-Wall -Wextra -Werror`;
- all 49 component-generator cases;
- the admission-loader UAPI and offline-mutant gate;
- admission-shell and file-graph checks;
- touched kernel object builds and a full kernel build;
- kernel `checkpatch.pl` with zero errors and zero warnings; and
- `git diff --check`.

## Failed and diagnostic evidence retained

Every precursor remains under `results/` and is excluded from the completion
claim:

- `split-private-convert-preflight-20260821a` has host `status.json` reason
  `stock BusyBox four-OFD marker absent`; that is only the first missing
  post-run marker found by the host after the guest aborted.  The actual first
  error in raw stdout is
  `reader-partial private conversion did not roll back exactly errno=91`.
  Diagnosis found that the first kernel implementation incorrectly equated the
  split writer frontier with the route's global operation sequence.  Reads
  legitimately advance the latter.  The source roles still require one exact
  shared frontier, but that independent Alpha coordinate is no longer
  conflated with the global call counter.
- `split-private-convert-preflight-20260821b` completed the new oracle from a
  dirty development kernel and is diagnostic evidence only.
- clean `split-private-convert-final-20260821a` reached the complete private
  conversion, E3 forensic, recovery, and final test markers, but a concurrent
  kernel diagnostic split the older userspace state-adapter-seal record.  The
  harness correctly recorded `failed` even though QEMU exited zero.  Parent
  commit `3c0abb7fef3c54a4f5ef0cadedf7ba8be62324cf` emits that record through
  the existing single-write `/dev/kmsg` evidence path.
- clean `split-private-convert-final-20260821b` completed the former aggregate
  marker, but it had no independent proof that either partial failpoint
  actually mutated a target and no real final-copyout failure.  It is retained
  as a clean diagnostic run and is not the result for this slice.

## Canonical real-KVM evidence

With both source worktrees clean and already equal to their pushed revisions,
the passing command was:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-private-convert-engagement-final-20260821a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-private-convert-final-20260821a \
  kvm-test
```

Raw evidence is preserved under
`results/split-private-convert-engagement-final-20260821a/`.  `status.json`
records `completed` and exit code zero.  `source.json` records clean, pushed
parent revision `613f7ed54921b5f8cc4b3a6a788d38a39fa8fb89`;
`kernel.json` records clean, pushed kernel revision
`ee13b9934d7e302964098658caffc92caf74a12a` and release
`7.1.8-gee13b9934d7e`.  The parent submodule gitlink is the same kernel
revision.  The kernel image SHA-256 is
`4bf3466f08a125d5552bf8f00ef41066f7698a5678f404b9e439dd69ae8e0d29`,
the initramfs SHA-256 is
`96390e035bb463ca355a52e24034c0a8f9d240022c2812f69b240eae64bd5fd8`,
and raw stdout SHA-256 is
`c855bcbb8cf58cbf39db007ab481b17e60cbd3f706b4c74c1c793300a7f9a91e`;
stderr is empty.

The atomic end-of-test log summaries are:

These four records are emitted together only after every conversion and cleanup
check has completed.  Their display order below (reader partial, writer partial,
copyout rollback, final success) is not execution order; the lifecycle above is
the actual order.  In particular, each failure summary's `graph_epoch` field is
filled from the later final-success reply.  The records summarize already
completed assertions and are not an event timeline.

```text
EBPFOS_SPLIT_PRIVATE_READER_PARTIAL_PASS reader_phase=IMPORTING reader_imported=1024 reader_extent_changed=1 writer_virgin=1 grants=BURNED,BURNED source_maps_mutated=0 graph_epoch=3 graph_mutated=0 gate=BPF_OPEN reader_prog=6 reader_map=6 writer_prog=7 writer_map=7 user_closed_fds=1 ids_destroyed=4
EBPFOS_SPLIT_PRIVATE_WRITER_PARTIAL_PASS reader_alpha_exact=1 writer_phase=IMPORTING writer_imported=1024 writer_extent_changed=1 grants=BURNED,BURNED source_maps_mutated=0 graph_epoch=3 graph_mutated=0 gate=BPF_OPEN reader_prog=10 reader_map=10 writer_prog=11 writer_map=11 user_closed_fds=1 ids_destroyed=4
EBPFOS_SPLIT_PRIVATE_COPYOUT_ROLLBACK_PASS request=PROT_READ result=EFAULT targets_alpha_exact=1 grants=BURNED,BURNED source_maps_mutated=0 graph_epoch=3 graph_mutated=0 gate=BPF_OPEN reader_prog=8 reader_map=8 writer_prog=9 writer_map=9 user_closed_fds=1 ids_destroyed=4
EBPFOS_SPLIT_PRIVATE_CONVERT_PASS source_schema=eee4a07cb179aee4 target_schema=303244deb5c78866 extents=1024->2048 bytes=18350560 frontier=16395 alpha_sha256=9c13c7261c8b79df98087b2ea7e7e7321375aefba0d170ff0aeaaa8f123fa2a0 partial_witnesses=2 copyout=EFAULT burned_pairs=3 failed_ids_destroyed=12 staged_states=2,2 staged_ids_destroyed=4 source_maps_mutated=0 graph_epoch=3 target_epoch=4 graph_mutated=0 published=0 adapter_state=1
```

The Alpha oracle checked the exact accumulated 18,350,560-byte history.  The
historical E3 hard gate reported `marker=334e55524f534642`,
`marker_observed=1`, and `fault_attempt_commits=0`; recovery completed and the
guest ended with `EBPFOS_TEST_PASS`.  The independent TSC/watchdog instability
warning recurred, but no required oracle was missing or failed.

The private-conversion calls occur only after the foreground streaming writers
have finished.  While each synchronous ioctl executes, the kernel keeps the
route `DRAINING` after acquired calls reach zero; the harness issues no
concurrent reads or writes and checks `BPF_OPEN` only after rollback or verified
success.  The earlier BusyBox and retired-native E4 markers are regression
context from the broader canonical guest, not evidence of application
continuity across this private conversion.  This slice publishes nothing and
retires no additional implementation: the active split-v1 graph remains at
epoch 3, so remaining calls into it are intentionally unchanged.  These facts
exclude uninterrupted-service, concurrent-cutover, publication, extinction,
and RQ3 claims.

## Boundary and next obligation

There is no graph publication, epoch-4 cutover, target operation dispatch, or
retirement of the split-v1 roles here.  Successful target grants are inspected
while staged and then discarded.  Therefore this result makes no atomic
publication, application-continuity, split-v2 replacement, retired-provider,
or RQ3 claim.  It is bounded supporting RQ1 mechanism-correspondence evidence,
not a full experiment and not the end of the whole-OS goal.

The next smallest obligation is not another private-conversion run.  It is a
reversible publication transaction that reuses the verified staged pair and
sealed adapter.  Under one final drain it must
recheck the source graph, epoch, frontier, Alpha digest, target identities and
exact authority; consume both grants at the single graph-swap linearization
point; publish both split-v2 roles in one new epoch; and prove rollback before
that point leaves no BPF IDs or graph mutation.  The KVM oracle must then show
unmodified application continuity through the cutover, correct split-v2 reads
and appends, old split-v1 role quiescence and ID retirement, and zero subsequent
calls into the retired split-v1 implementation.
