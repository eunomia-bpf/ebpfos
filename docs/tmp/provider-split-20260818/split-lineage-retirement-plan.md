# Split lineage retirement gate

Date: 2026-08-18

## Decision

The split graph is not complete while every foreground role call still pins
the retained E4 binding before it pins the selected reader or writer binding.
E4 no longer executes, but it remains live authority and retains the old
program, state map, and map lease.  This gate makes the runtime correspond to
`ProviderSplit.tla`: calls captured before retirement may drain, retirement is
a stuttering graph step, and every later call can acquire only its selected
role.

Keep this experiment behind the existing kernel-private split-control ioctl.
Add one operation, `RETIRE_LINEAGE`, rather than a public UAPI or a second
controller.  The stable route ID, graph epoch, implementation provider ID, and
schema remain immutable lineage metadata.  Successful retirement only drops
the live E4 binding, program alias, map alias, and map lease; it does not mint a
new graph epoch or expand either role's rights.

## State and invariant

Let `L` be the E4 lineage binding, `R` and `W` the role bindings, `A_L` the
number of successful post-publication calls that pinned `L`, and `F_L` the
value frozen at retirement.

Before retirement an acquired split call pins `(L, R)` or `(L, W)`.  After
retirement it pins only `R` or `W`.  The transition is legal only when:

```text
graph = Split(R, W)
route = active
gate = BPF_OPEN
publish_frontier <= fr = fw <= s
alpha(R, fr) = alpha(W, fw)
repair_pending = false
replay_fault_armed = false
inflight = 0
L is live and current
```

The postcondition is:

```text
lineage_retired = true
live_lineage_binding = none
live_lineage_prog = none
live_lineage_map = none
live_lineage_map_lease = none
A_L = F_L forever
graph, epoch, route, R, W, fr, fw, s, abstract file state unchanged
gate = BPF_OPEN
```

`lineage_retired` is monotone.  A second retirement returns `EALREADY`; stale
route, epoch, or frontier expectations return `ESTALE`.  A writer-ahead route,
pending repair, armed replay fault, migration, recovery, policy mismatch, or
non-split graph must fail without changing authority or reopening a fenced
route.

## Linearization and ownership

Use the existing order: global admission publish gate, route `op_lock`, then
route `admission_lock`.

1. Validate exact route, graph epoch, reader frontier, writer frontier, graph
   shape, signed binding uses, and current policy.
2. Change `BPF_OPEN` to `DRAINING` while holding the publish gate.  This is the
   admission fence; wake waiters and wait until `acquired_calls == 0`.
3. Revalidate every premise.  Export the full authoritative writer image and
   validate the reader's full image at the same epoch/frontier.  Equal numeric
   frontiers alone are not sufficient to destroy the predecessor.
4. Prepare the success reply, including predecessor provider/program/map IDs,
   `A_L`, `F_L`, and `lineage_retired = 1`.  Copy it to userspace before the
   semantic mutation.  Copyout failure restores `BPF_OPEN` and retains E4.
5. Set the monotone retirement bit, freeze `F_L = A_L`, detach the E4 binding,
   program/map aliases, and map lease, and reopen `BPF_OPEN` in one locked
   publication step.
6. Outside the locks, release the detached map lease and binding.  Existing
   split-role bindings remain unchanged.  No writer or reader program runs in
   this transition.

The call acquisition path checks the monotone bit while holding the publish
gate.  Before it is set, it acquires E4 and then the selected role and counts
one lineage use.  After it is set, it acquires only the selected role.  Call
validation accepts this role-only pin only for the immutable split graph; a
combined route can never use the exception.

## Runtime oracle

Extend the existing signed fault-test sequence after the successful reader
repair:

1. Submit one stale-frontier retirement and require `ESTALE` with unchanged
   split status.
2. Retire at the synchronized frontier.  Require the exact E4 provider,
   program, and map IDs in the reply, `lineage_retired = 1`, and
   `lineage_acquires == lineage_acquires_at_retire`.
3. Repeat the same operation and require `EALREADY`.
4. Close the userspace E4 admission, program, and map FDs.  Require
   `bpf_prog_get_fd_by_id(old_prog_id)` and
   `bpf_map_get_fd_by_id(old_map_id)` to return `ENOENT`, proving the route no
   longer retains executable code or state.
5. Append and read through the split pair.  Require byte-exact reader/writer
   maps, unchanged route/graph identity, zero active predecessor program/map
   IDs, and unchanged frozen lineage-use counters.
6. Arm another one-shot replay failure after retirement, commit one writer
   delta exactly once, observe the closed reader, repair from the writer, and
   read the new tail.  This proves the repair path itself has no hidden E4
   dependency.

The positive marker must report the retirement frontier, frozen lineage-use
count, destroyed E4 program/map IDs, post-retirement frontier, repaired
frontier, exact-once result, and `post_retire_lineage_delta=0`.  The canonical
`make kvm-test` remains the acceptance gate, and every prior split, recovery,
admission, and verifier marker must remain green.

## Formal correspondence and deliberate limits

The admission fence and `acquired_calls == 0` implement `oldAdmissionOpen =
FALSE` and `oldInflight = {}` before `RetireOld`.  Freezing the monotone use
counter implements `oldUseAtRetire`, while role-only acquisition implements
`NoRetiredProviderUse`.  The existing canonical TLC gate, retirement witness,
and `retire_before_drain` mutant remain mandatory static checks.

This slice does not claim crash persistence, policy rotation of an already
split graph, multi-route atomic retirement, revocation of an independently
held userspace BPF FD before the holder closes it, or liveness under a caller
that never releases an in-flight operation.  Full-image pair validation holds
the route closed and may be expensive; replacing it with a signed incremental
state commitment is a later optimization, not a premise to weaken here.
