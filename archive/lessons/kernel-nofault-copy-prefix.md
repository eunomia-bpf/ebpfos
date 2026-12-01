# A matching nofault status can hide erased destination writes

Two nofault APIs can return the same error and preserve context while leaving different destination bytes. Replacing one with the other is not faithful when the Linux source can observe the completed prefix or failing instruction's writes.

## What happened

On 2026-10-10 [b0190943](https://github.com/eunomia-bpf/ebpfos/commit/b0190943), the [partial kernel nofault copy prototype](../experiments/proto/archive/native-abi/nofault-copy-prefix/README.md)
ran 4,800 native `copy_from_kernel_nofault` and 4,800 compiled helper calls
in KVM. Both returned EFAULT on 3,008 calls and preserved inherited
page-fault-disable counts 0/2, IRQ state, preemption count and RCU depth at
measured native boundaries. Nevertheless their buffers differed on every
failed copy. On 1,472 failed calls the native destination retained completed
loads, totaling 16,768 source bytes that `bpf_probe_read_kernel` cleared.
The control included 2,400 actual hard timer callbacks; successful copies
and writes beyond the requested length matched in both contexts.

In this x86 image, `kernel/mm/maccess.c` processes 8-byte loads, then 4/2/1
for the tail. A 15-byte request with 12 readable bytes retained 12 source
bytes. A 24-byte request with 12 readable retained eight and wrote that same
word again at the failing load's destination. Thus readable bytes, completed
copy bytes and changed destination bytes are different quantities. The
faulting word's contents are image observations; the control validates the
completed prefix and records the rest without guessing a portable failure
value. This extends [the failed-destination lesson](nofault-copy-error-destination.md).

## Root cause

`bpf_probe_read_kernel_common` in `kernel/include/linux/bpf.h` explicitly
zeros the whole requested destination on a negative native copy return.
Comparing status alone would miss that loss of earlier writes. For a source
that observes those writes, faithful compilation needs the source load/store
sequence and exception continuations, rather than a bulk substitution based
on a common error code. This is a semantics result, with no product lowering,
verifier change or WK admission claim.

Raw: `results/px3-nofault-copy-prefix-20261010-01/`. The prototype README
analyzes the run and its neighboring committed CSV contains counts, verdicts,
context observations and full destination snapshots. Compressed logs retain
the actual image's native-copy and admitted compiled instruction evidence.

## Options and trade-offs

A bulk probe helper is convenient, stock-admitted and has an explicit status, but its all-zero error destination erases source writes. Treating all failed bytes as unobservable requires a source proof; it is false for a source that examines the destination. Instruction-level load/store and exception continuation lowering preserves completed effects and exact fault behavior, at substantial compiler/entry effort and potentially larger code. It must still meet stock rules and [Design P1/P3/P4](../../docs/design.md). The fixture's 142 slots/627 JIT bytes include instrumentation, not an isolated copy-cost comparison; no generic product lowering or runtime speed result follows.

## Decision and rule location

[Linux maccess](../../kernel/mm/maccess.c) and [the BPF helper](../../kernel/include/linux/bpf.h) define the observed difference. [Design P4](../../docs/design.md) owns source memory effects and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. The prototype records complete buffers and completed prefixes, leaving the product translation open.

## Notice it early

Test requests that fault after one or more successful loads, with byte patterns and guards beyond the requested length. Compare full destination snapshots and source status; readable extent, completed prefix and changed bytes are separate quantities. Do not infer the failing word's portable value from one image.

## Related lessons

[Failed copy destination](nofault-copy-error-destination.md), [store-prefix effects](nofault-store-prefix-effects.md), [fault status and stores](fault-status-store-effects.md), [store-event oracle](store-event-versus-final-value.md), [exception-table types](exception-table-types.md).
