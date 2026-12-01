# A queued NMI reused IST after the active handler returned

Accepting another NMI request does not imply immediate nested execution. Confusing a pending request or a C++ body counter with completion of the assembly entry frame can misstate when IST storage is still owned.

## What happened

On 2026-10-10 [20e81592](https://github.com/eunomia-bpf/ebpfos/commit/20e815921) published this bounded native control. This lesson reads the published evidence, with no new execution.

An accepted NMI request and a delivered NMI are separate events. In the
[queued-NMI prototype](../../experiments/proto/archive/native-abi/nmi-queued-ist/analysis.md),
the host queues a second actual KVM NMI while the first native handler has
four live stack words on IST1. All 64 pairs complete, delivering 128 NMIs,
with maximum C++ handler depth one, all scratch words intact and zero
unexpected failures.

The second request becomes pending while NMI blocking remains set. At the
first assembly tail, after C++ and register restoration but before IRETQ,
KVM still reports blocked=1 and pending=1. At the second tail it reports
blocked=1 and pending=0; after both returns it reports blocked=0, pending=0.
Every second frame saves the same main-loop RIP/RSP as the first frame,
rather than a location inside the NMI handler. Both compiled bodies use
the same scratch address, `0x1dff20`, after sequential hardware entries.

## Root cause

This measured path reuses IST storage without overlapping the live words
of its two invocations. It also exposes two misleading measurements:
successful KVM_NMI does not mean immediate handler execution, and a C++
depth counter reaches zero before the assembly entry has released its
hardware frame. Waiting inside the first body for the queued invocation
would stop the return that permits this delivery; the fixture uses finite
work and waits only after returning to the main loop.

The conclusion is bounded to ordinary queued NMIs and nonfaulting IRETQ
returns at explicit I/O checkpoints. It does not establish safety for an
exception taken inside NMI, an exception's own return, faulting IRETQ,
arbitrary instruction boundaries or private BPF stacks. A follow-up should
measure exception-return unblocking while an outer NMI's stack is still
live. [Design P4/P7/P8](../../docs/design.md) owns faithful entry and context
semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the safety and evidence rules.
No product rule, gate or verifier change follows from this native control.

Evidence: `results/px3-nmi-queued-ist-20261010-01/`, analyzed by the prototype
README and its neighboring [450-record CSV](../../experiments/proto/archive/native-abi/nmi-queued-ist/measurements.csv).
Native Clang 18.1.3, KVM API 12, host Linux `6.8.0-124-generic` #124-Ubuntu;
2 MiB supervisor RWX fixture mappings and one retained flat-ELF RWX warning.
No Linux guest entry, BPF admission/JIT, timing or whole-image run is claimed.
See the preceding [partial-entry stack/root lesson](gs-and-nmi-entry-state.md#nmi-partial-entry-stack-and-root).

## Options and trade-offs

Reusing the same IST storage after a complete nonfaulting return is compact and worked at the explicit checkpoints. Assuming every NMI remains non-nesting is easier and exceeds this scope; [exception return](gs-and-nmi-entry-state.md#nmi-exception-return-live-stack) supplies a distinct live-stack counterexample. Separate nesting storage needs more stack/TSS bookkeeping and faithful restoration, with unmeasured machine-operation cost. Waiting inside the active body for the pending handler can prevent the return needed for ordinary queued delivery. Finite source work and actual return preserve the measured contract. [Design P4/P7/P8](../../docs/design.md) requires faithful entry semantics; no stock-verifier or compiled-runtime performance claim follows.

## Decision and rule location

The native prototype owns its finite work and explicit queue/tail/main-loop observations. [Design Execution](../../docs/design.md) owns context and entry lifetimes; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. The recorded maximum C++ depth one is not a proof of all entry paths, nor does counter zero release the still-live assembly frame.

## Notice it early

Record request acceptance, blocked/pending snapshots, body depth and saved frame addresses separately. Inspect the assembly tail after C++ returns. Compare ordinary queued delivery with exception-return paths before reusing a stack or declaring a universal non-nesting property.

## Related lessons

[Exception-return nesting](gs-and-nmi-entry-state.md#nmi-exception-return-live-stack), [partial-entry stack/root](gs-and-nmi-entry-state.md#nmi-partial-entry-stack-and-root), [execution context](../../docs/dev/lessons/execution-context.md), [private stack guard](private-stack-entry-guard.md).
