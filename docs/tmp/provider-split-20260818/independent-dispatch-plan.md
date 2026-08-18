# Independent split dispatch gate

Date: 2026-08-18

## Decision

The next runtime slice will stop using E4 as the foreground implementation.
After a split graph is published, a read acquisition executes the signed
reader program and an append acquisition executes the signed writer program.
The old E4 binding remains pinned as exact lineage and recovery input, but is
not a foreground dispatch target.

Keep one externally visible file state.  The route `op_lock` already
serializes provider calls, so a successful append can update the writer and
then replay the same committed delta into the reader before any read can enter.
No asynchronous queue, background controller, or new public UAPI is needed for
this gate.

## State invariant

Let `s` be the route's total call sequence, `fw` the writer state frontier,
and `fr` the reader state frontier.  A read advances `s` but does not mutate a
provider map.  Whenever the split route is open to foreground acquisition:

```text
graph = Split
route.state = Active
route.gate = BPF_OPEN
publish_frontier <= fw = fr <= s
alpha(writer, fw) = alpha(reader, fr)
```

Each acquisition pins the immutable graph epoch, the E4 lineage binding, and
the selected role binding.  The program executed by the call must be the
program named by that role binding.  A reader grant can never authorize a
foreground append, and a writer grant can never authorize a foreground read.

## Append protocol

1. Acquire and pin the writer edge before taking `op_lock`.
2. Under `op_lock`, revalidate the graph, role identity, and equal frontiers.
3. Execute the append once against the writer at sequence `s + 1`.  The
   writer's canonical commit is the append linearization point because the
   provider map has no rollback operation.
4. If the writer denies or faults before its canonical commit, return the
   error without changing the route or reader.
5. If the writer commits, replay that exact sequence, cookie, offset, payload,
   and resulting size as a shadow migration operation through the reader
   binding.
6. Advance `fw`, the route frontier, visible size, write counters, and the
   userspace iterator exactly once.  A committed writer result is reported as
   success even if the reader replay fails; returning an error would invite an
   unsafe duplicate retry.
7. If the reader result validates, advance `fr` to the same frontier and keep
   the route open.  Otherwise close the route before releasing `op_lock` and
   retain the exact writer-ahead frontier and pending delta for repair.

The shadow replay is authorized by the reader descriptor's `file.migrate`
capability, not by `file.append`; the graph still selects the writer for every
foreground append.

## Failure boundary

A reader replay failure occurs after the private writer map has committed.
This gate must fail closed: it records the writer-ahead frontier and exact
pending delta, closes foreground acquisition, acknowledges that committed
append exactly once, and never lets the stale reader serve data.  It must not
silently fall back to E4 or replay the writer operation.

The recovery sub-gate will rebuild the reader from the authoritative writer
state, validate the complete image at `fw`, advance `fr`, and only then reopen
the route.  It never reruns the already acknowledged writer append.  Until that recovery
path is proved, the happy-path dispatch commit may not claim reader-fault
tolerance.

## KVM gate

After split publication, append a new payload and prove:

- two append/read rounds both succeed, including the second append after a
  read-only gap in the route sequence;
- the writer and reader private maps both advance to the second append
  sequence and contain the complete expected file;
- the retained E4 map remains at the publication frontier and does not contain
  the append;
- a foreground read returns the new payload through the reader program;
- reader and writer identities and frontiers stay distinct/equal as required;
  and
- all signed admission, recovery, provider-verifier, and streaming regression
  markers still pass.

The pass marker must include E4, reader, and writer program/map IDs, the
publication frontier, the synchronized frontier, byte count, and proof that
E4 stayed unchanged.  A clean committed-SHA `make kvm-test` on Will remains
the authoritative gate.

## Following gate

Add a deterministic shadow-replay fault workload and prove the writer-ahead
record, reader rebuild, exactly-once completion, and fail-closed behavior if
repair itself cannot validate.
