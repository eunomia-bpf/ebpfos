# Retired split-graph cold restore formal result

Date: 2026-08-20

## Scope

This slice closes the formal prerequisite for the planned component-graph cold
restart.  It does not add a kernel ABI or claim runtime persistence.  The
bounded provider-split model now drains and detaches both post-E4 role
instances, leaves the stable file object in a provider-free fail-closed state,
rejects an invalid restore without changing that state, and consumes the
checkpoint once to publish fresh reader/writer instances at a new graph epoch.

The abstract projection remains only application append history and read
results.  Seal, invalid-record rejection, and restore are stuttering steps.
After restore, the ordinary writer-commit/reader-acknowledgement path performs
a real new abstract append.

Revisions at validation were eBPFOS model commit `72b33c2` and unchanged
kernel pin `158f71e2b25abdc795b6ea66cef698392249984a` on branches
`whole-os-composition` and `ebpfos/v7.1.8` respectively.

## Model obligations

The new state records checkpoint identity, canonical writer and reader images,
frontier, source epoch, restore generation, admission state, acquired role
tokens, live role instances, validation, and one-shot consumption.  Seven
canonical invariants require:

- calls and reads remain closed while checkpointed;
- neither role provider is live while checkpointed;
- the retired E4 predecessor never becomes executable again;
- restore preserves the checkpoint as an exact prefix of abstract state;
- restored roles are both live and use fresh instance generation two;
- a consumed checkpoint cannot return to the checkpointed state; and
- unequal, corrupt, mixed, or unvalidated restore state is never published.

The existing split, authority, epoch, refinement, reader-repair, and retired-
provider invariants remain enabled.  `AcquireRole`/`CompleteRole` make seal
quiescence explicit rather than inferring it from equal data frontiers.

## Validation

The static contract gate passed.  TLC 2.19 then exhaustively checked the
canonical `Writes={w1,w2}`, one-call, three-epoch bound:

```text
Model checking completed. No error has been found.
5983 states generated, 2796 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 15.
```

Coverage required nonzero successors for all prior transitions plus role
acquire/complete, checkpoint seal, invalid-record rejection, and restore.  The
two new false-invariant gates reached:

```text
checkpoint_sealed=1 old_roles_detached=1 fresh_pair_restored=1 post_restore_append=1
1682 states generated, 985 distinct states found, 376 states left on queue.

invalid_record_rejected=1 route_closed=1 providers_live=0 state_unchanged=1
396 states generated, 271 distinct states found, 146 states left on queue.
```

All ten prior split mutants still fail their intended invariant.  Ten new
single-premise mutants were also caught: seal before drain, seal unequal role
images, reopen while dormant, retain one live role, restore only one role,
reuse the checkpoint, resurrect E4, publish without validation, accept a
corrupt image, and reuse the destroyed role instances.

No KVM run was required for this formal-only change because it cannot affect
the canonical build or guest path.  The latest preserved runtime evidence
remains `results/split-lineage-retire-committed-20260818a/`, which completed
cleanly with E3 forensic/recovery, split repair, lineage retirement, and final
`EBPFOS_TEST_PASS` markers.

## Boundary and next step

This is bounded safety without fairness, crash durability, SHA-256
correspondence, signature verification correspondence, kernel memory-ordering
proof, or cross-boot rollback protection.  `OldCalls` is a finite token set,
not a liveness proof that production calls eventually drain.

The next implementation slice is the kernel-private `SEAL` operation only:
add dormant checkpoint identity/state to the existing split graph, close the
publish gate, drain acquired split calls, fully export the writer and validate
the reader at one frontier, copy image then manifest, and atomically detach
both role bindings.  Its first KVM oracle must require `ESHUTDOWN` for the
already-open file descriptors and eventual `ENOENT` for both original role
program/map IDs while E4 remains unreachable.  Do not implement `RESTORE`
until that fail-closed seal boundary passes.
