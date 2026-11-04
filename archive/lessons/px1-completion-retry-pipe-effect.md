# Retrying stale result state can duplicate an already completed pipe effect

A replacement request's final success status can hide two executions of its
OS effect. A notification redirected from an old producer does not establish
that the selected request's copied “in progress” status describes the actual
progress of that producer.

## What happened

On 2026-10-10, [0021234d](https://github.com/eunomia-bpf/ebpfos/commit/0021234d8c9955b31cc07bc953d62e3d81c6021a)
published the [native prototype](../../experiments/proto/archive/runtime/completion-retry-pipe-effect/README.md), which
lets an admitted producer write one or seven bytes to a real Linux pipe,
then report success through its saved old request while signaling the selected
replacement completion. A consumer explicitly retries the same native pipe
write when its selected status remains `-EINPROGRESS`. Unchanged and whole-request
reload methods keep result stores and notification on the same object.

KVM `results/px1-completion-retry-pipe-effect-20261010a/` delivered all 48
notifications. All 16 completion-only consumers retried, and their receivers
observed two complete identical byte strings. All 32 controls observed one.
The original writes contributed 192 bytes and retries added 64; receivers
read all 256 bytes to EOF. Every selected final status was 0 and final result
was the expected single-write length, including all duplicate cases. Both
completion queues were empty after joins. [Analysis and adjacent CSV](../../experiments/proto/archive/runtime/completion-retry-pipe-effect/analysis.md)
retain complete received histories, matched unchanged histories and two exact
serial-message reassemblies: 53 records, 15,852 bytes. Locked copy/publication
measured 80–540 ns, without an ordinary-call or general switching-cost claim.

## Root cause

The [previous result-owner lesson](px1-completion-result-owner.md) exposed stale
selected payload after delivered notification. Here the consumer acts on that
stale status. The old producer's full `kernel_write` already returned success
before its completion signal; the selected consumer's retry starts after wake.
The second successful write changes selected status/result to the expected
values but cannot remove the first byte sequence already published to the pipe.
Actual receiver history, rather than a final count/status alone, exposes the
repeated effect.

This differs from [partial-write entry replay](px1-entry-restart-partial-effects.md):
the original whole operation completed, and copied stale state caused a separate
full execution. Native [write](../../kernel/fs/read_write.c),
[pipe](../../kernel/fs/pipe.c) and
[completion](../../kernel/kernel/sched/completion.c) operations behaved as called.
The retry policy is deliberately implemented by the diagnostic; Linux does
not automatically retry these requests.

[Design](../../docs/design.md) owns faithful call effects and replacement state.
Whole-request reload preserved one output in this controlled fixture by
keeping stores and signaling on the same selected object. It changes producer
addressing explicitly; it is not an arbitrary old-frame repair, cancellation
proof or deduplication mechanism. No product policy or forwarding path was added.

## Options and trade-offs

Retrying stale status can repair local final fields cheaply while repeating an
already committed OS effect. Keeping producer stores, signal and consumer reads
on one selected request preserves these controls but requires explicit stable
addressing and does not redirect arbitrary old frames. Draining the old operation
before migration avoids split progress at a possible waiting cost. Deduplication,
compensation or cancellation would require source-specific effect and ordering
arguments, extra state and failure handling; none is tested here. P4/P5 in
[design](../../docs/design.md) requires preserved effect history and whole-call epochs,
not just a successful final field snapshot. Instrumented intervals do not choose
a performance winner, and no stock-verifier or compiled protocol gain follows.

## Decision and rule location

[Design Safety](../../docs/design.md) owns faithful effects, migration and rollback.
This diagnostic records completed-effect replay separately from partial-write
restart and stale payload. It adds no retry, forwarding or deduplication policy
to the product.

## Notice it early

No partial I/O, cancellation, rollback, BTF migration, concurrent publication,
reclamation, weak-architecture proof or compiled eBPF was tested. Both requests
remain resident. The raw console is unchanged: only two completely retained
prefix/suffix pairs were joined in a parsing view, following the existing
[serial-interleaving lesson](interleaved-serial-records.md), with both kernel
messages recorded separately in CSV.

Commit the old effect before signaling, then record the consumer's first status,
its retry decision, final fields and complete external output through EOF.
Successful final fields cannot establish a single execution of the effect.

## Related lessons

[Stale result owner](px1-completion-result-owner.md),
[partial-effect entry restart](px1-entry-restart-partial-effects.md),
[store events versus final values](store-event-versus-final-value.md),
[serial interleaving](interleaved-serial-records.md).
