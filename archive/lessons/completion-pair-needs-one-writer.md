# Separate completion calls left a partial failed request

The [allocator completion counterexample](../archive/experiments/rt-component-runtime/bound-completion-analysis.md)
runs two actual source entries in separate native and eBPF KVM guests. After
the first returns, completing its input succeeds; releasing the wrong execution
slot then returns `-ESTALE`. The composed request fails with its input already
done and both reservations still held. Raw
`results/rt-completion-pair-unsafe-20261013-02/` and its adjacent CSV retain
both full records. No source effect is repeated or graph retired.

Unique execution tickets prevent wrong-slot release, but two independently
serialized operations cannot promise unchanged paired state on failure.
Validating only the second transition after committing the first is too late;
rolling back from a copied input could also overwrite a later accepted job.

Product C now checks both retained tickets and both record states under one
inventory writer before completing either record. Successful completion marks
the input done and releases its execution reservation together. Mismatch and
pending-entry refusal leave both unchanged; duplicate completion returns
`-EALREADY` for the same finished pair. Concurrent finishers execute no new
source work. The primary pair completes 168 inputs/336 original calls, and
fresh actual-manager replacement passes on this operation too.

The caller must have the terminal source result and retry only completion,
never the already completed source effect. This is failure atomicity under the
existing writer protocol, not atomic visibility to unsynchronized readers or
general detection of source return. Stable inventory membership, allocation
lifetime and pointer association remain owner obligations. Unbound completion
keeps its separate contract.

[Design Safety](../../docs/design.md#safety) and the [switching obligations](../history/idioms/component-switching.md)
own conservation and source progress. [Execution ticket namespace](../history/lessons/execution-ticket-namespace.md)
describes the prerequisite ticket repair. No new verifier or kernel rule follows.

## Pending reservation returned without its input, 2026-10-13

The [pending-input return differential](../archive/experiments/rt-component-runtime/pending-defer-analysis.md)
repeats the paired-state problem before source entry. Releasing a pending
execution reservation succeeds, but leaves its accepted input claimed. A fresh
entry request returns `-EBUSY` even though the reservation is free; both KVM
guests execute zero source calls in this diagnostic. Separate per-record
transitions cannot return this work to waiting together.

The compiled `ebpfos_arrival_defer_bound` validates the bound claimant, pending
holder and live version/kind before changing either record. It retains the
accepted operation and arguments, clears the claimant and releases the holder
under one writer. A new dispatch uses a new ticket. Executing or saved entries
refuse: returning their input would permit repeating source work. This is a
pre-entry handback, not source cancellation, owner-death recovery or a saved
continuation. The entry owner must mark execution before calling the source.

## Pending work crossed a layout publication, 2026-10-13

The [combined allocator measurement](../archive/experiments/rt-component-runtime/pending-handoff-analysis.md)
retains an old pending input after both actual old calls return. That last holder
refuses copying, publication and retirement. The compiled handback makes its
unchanged acceptance/arguments waiting, with no source effect. They survive
copy cancellation and registration rollback, then complete once under a fresh
claim in the newly published layout. The old claim cannot enter, return or
complete the new reservation. The existing compiled operations suffice; no
new check or rule follows. Inactive candidate copies may retain copied bytes
on abort; the active post-drain state and accepted input remain preserved.
