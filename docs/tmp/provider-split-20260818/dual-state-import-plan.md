# Dual-provider state import gate

Date: 2026-08-18

## Decision

Do not switch split dispatch directly from the combined E4 map to the two
fresh role maps.  The next runtime gate first imports the exact quiescent E4
image into the independently sealed reader and writer programs, validates both
images against the source frontier, and only then publishes the immutable
split graph.

This is the smallest gate that establishes real independent provider state
without simultaneously introducing foreground replication and reader-fault
recovery.  Foreground read and append dispatch remain on E4 for this gate; the
role programs and maps become state-ready proof objects rather than empty
authority tokens.

## Required invariant

At the publication frontier `f`, with combined implementation state `x_e4`
and role states `x_r` and `x_w`, publication requires:

```text
graph = Combined
acquired_calls = 0
reader_grant = Staged
writer_grant = Staged
reader_prog != writer_prog
reader_map != writer_map
alpha(x_e4, f) = alpha(x_r, f) = alpha(x_w, f)
```

The reader and writer descriptors must still name the same exact E4
predecessor, policy generation, transition, schemas, ELF/load image, initial
map identity, and resource bounds.  Their capability masks remain disjoint for
foreground operation selection.

## Protocol

1. Atomically claim both sibling grants and change the route gate from
   `BPF_OPEN` to `DRAINING`.
2. Wait until every acquired E4 call has released its implementation and
   authority references.
3. Fix the route sequence, visible size, epoch, E4 program/map identity, and
   content identity under `op_lock`.
4. Export every byte from E4 at that exact frontier into a bounded kernel
   snapshot.  The staged-grant count prevents policy rotation; `DRAINING`
   prevents foreground calls and competing route transactions.
5. Import the snapshot independently through the reader program and the writer
   program using their private maps and the same graph epoch.
6. Export both candidates and compare every byte and final frontier with the
   source snapshot.  Empty objects still require DESCRIBE and end-of-image
   validation.
7. Copy the proposed identities and frontier to userspace, revalidate the
   source route and both staged grants, consume the pair, and publish one split
   graph at the existing final linearization point.

Large export/import work must not hold the global admission gate.  The global
gate is held only for claim, current-policy checks, final consume, and graph
publication.  Candidate maps are not reachable through the route before the
linearization point.

## Failure semantics

Any source export, role import, candidate export, userspace copyout, or final
revalidation failure burns both grants, leaves the combined graph and E4 state
unchanged, and reopens the route.  Imported candidate state belongs only to the
burned bindings and is never published or reused.  Provider IDs may be skipped,
but no graph, grant, or application-visible state may be partially committed.

The private experiment ioctl remains outside public UAPI.  Replacement of an
already split graph continues to fail with `EOPNOTSUPP`.

## KVM gate

Extend the existing signed fault-test workload so that it proves, before the
post-publication foreground append:

- swapped reader/writer roles fail atomically and leave both grants fresh;
- reader and writer program IDs and map IDs are pairwise distinct;
- both grants are consumed by the one successful publication;
- direct inspection of each private V2 map matches the exact E4 frontier,
  visible size, epoch, last-write sequence, and complete byte model;
- retry fails with `EALREADY`; and
- the existing E4 append/read continuity and all recovery/verifier regressions
  still pass.

The pass marker must report the imported byte count and both independent map
IDs.  A clean committed-SHA `make kvm-test` on Will remains the authoritative
gate.

## Next gate

Only after this import premise is real may foreground routing switch to the
role programs.  That later gate must make the writer commit authoritative,
synchronously replay the exact delta into the reader before reopening reads,
record separate frontiers, and recover a failed reader without replaying the
writer.
