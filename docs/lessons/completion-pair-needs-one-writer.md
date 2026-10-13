# Separate completion calls left a partial failed request

The [allocator completion counterexample](../../experiments/rt-component-runtime/bound-completion-analysis.md)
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

[Design Safety](../design.md#safety) and the [switching obligations](../idioms/component-switching.md)
own conservation and source progress. [Execution ticket namespace](execution-ticket-namespace.md)
describes the prerequisite ticket repair. No new verifier or kernel rule follows.
