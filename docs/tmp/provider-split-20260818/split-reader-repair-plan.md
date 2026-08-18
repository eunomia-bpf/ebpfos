# Split reader repair gate

Date: 2026-08-18

## Decision

Add one kernel-private experimental control ioctl at number `0x39`; do not add
a public UAPI, controller, background worker, or queue.  The ioctl has three
operations:

1. `STATUS` returns the split graph epoch, route state and gate, reader and
   writer frontiers, the pending sequence, cookie, offsets, size and payload
   digest, and whether one replay fault is armed.
2. `ARM_REPLAY_FAULT` arms exactly one failure immediately before the next
   reader shadow replay.  It is accepted only for a signed test-only split
   graph and requires `CAP_SYS_ADMIN`.
3. `REPAIR_READER` exports the complete authoritative writer image, imports it
   through the admitted reader program, validates the reader image byte for
   byte, and reopens the route only after validation succeeds.

Every operation names the expected route ID, graph epoch, and both state
frontiers.  A stale controller therefore fails rather than acting on a newer
route state.  The existing immutable graph and retained binding references
remain the authority for the programs used by repair; userspace cannot supply
a replacement program, map, or identity.

Mutation operations stage their success reply and require `copy_to_user` to
succeed before arming the fault or reopening the route.  An invalid userspace
result pointer therefore cannot create an ambiguous successful mutation.

## State machine

Let `s` be the total route sequence, `fw` the writer state frontier, and `fr`
the reader state frontier.  The externally observable states are:

```text
Synchronized:  publish_frontier <= fr = fw <= s, pending = none, gate = open
WriterAhead:   publish_frontier <= fr < fw = s, pending.sequence = fw,
               pending.visible_after = visible_size, gate = failed
```

`ARM_REPLAY_FAULT` changes only an experimental one-shot bit in
`Synchronized`.  On the next append, the writer's canonical commit remains the
linearization point.  The kernel consumes the fault bit before reader replay,
records the exact sequence, cookie, offsets, size, and payload, advances
`fw` and `s`, closes the route, and returns the already committed byte count.
It never reports an ambiguous append error and never reruns the writer.

`REPAIR_READER` is serialized by the route operation lock while foreground
acquisition is already closed.  It takes no writer mutation: writer export is
read-only, reader import is followed by full-image validation at `fw`, and E4
is neither executed nor used as a state source.  Its final linearization point
sets `fr = fw`, clears the pending record, changes the route from fenced to
active, and opens the admission gate.  Until that point every failure leaves
`WriterAhead` closed with the original record intact.

## Deterministic validation fault

The repair operation has one test-only flag that imports an image with one
byte changed, restores the canonical writer snapshot in scratch memory, and
then performs normal full-image validation.  The mismatch must return
`EREMOTEIO`.  This exercises the real import and comparison path rather than a
synthetic early return.  It is rejected for an empty image and outside a
signed test-only graph.

After this failed repair, `STATUS` must report the same writer-ahead frontier
and pending record, foreground reads must still fail, and the writer image
must be unchanged.  A subsequent unmodified repair must overwrite the reader
with the authoritative writer image and may then reopen the route.

## KVM gate

Extend the signed fault-test workload after the existing two synchronized
append/read rounds:

- arm one replay failure from an exact synchronized frontier;
- append once and observe a successful byte count exactly once;
- prove the writer advanced, the reader did not, the route is fenced/failed,
  and the pending record exactly describes that append;
- prove a foreground read cannot observe the stale reader;
- run the corrupted-import repair and observe `EREMOTEIO`, unchanged writer
  state, unchanged pending record, and a still-closed route;
- run normal repair, then prove `fr = fw`, no pending record, an open route,
  byte-identical reader and writer images, and a foreground read containing the
  append; and
- prove E4 remains unchanged and the writer append/counters were not replayed
  by either repair attempt.

The pass marker must include the pre-fault frontier, writer-ahead frontier,
repaired frontier, byte count, pending sequence and size, all three program/map
identities, the injected validation errno, and exactly-once evidence.  The
canonical acceptance gate remains a clean committed-SHA `make kvm-test` on
Will, with raw result metadata and artifact hashes retained outside Git.

## Non-claims

This gate repairs one deterministic reader replay failure on one file route.
It does not yet prove crash recovery across reboot, concurrent multi-route
repair, writer replacement, asynchronous replication, split-graph policy
rotation, or retirement of the E4 lineage binding.
