# An exception return admitted another NMI onto a live IST stack

NMI blocking is not a lifetime guarantee for the outer handler's stack across exception returns. A second NMI can choose the same IST storage while the first handler's locals and saved frame are still live, even with ordinary interrupts disabled.

## What happened

On 2026-10-10 [091fff3d](https://github.com/eunomia-bpf/ebpfos/commit/091fff3d) published this native two-level control. This lesson reviews the reported evidence rather than rerunning it.

NMI blocking did not protect the complete lifetime of a native NMI handler
that took and returned from another exception. The
[exception-return prototype](../../experiments/proto/archive/native-abi/nmi-exception-return/README.md)
delivers 128 actual KVM NMIs and 64 real UD2 exceptions in 64 small carriers.
Every carrier reaches C++ NMI depth two while the first body's locals and
saved entry frame are still live.

The #UD handler runs on separate IST2 and queues the second NMI. At its
assembly tail, before IRETQ, KVM reports blocked=1, pending=1. Each second
NMI frame saves the instruction immediately after UD2 and the outer body's
RSP, rather than the main entry's return state. After the nested NMI returns,
the outer body resumes with depth one and blocked=0, pending=0. IF/DF remain
clear at the measured boundaries; disabling ordinary interrupts did not
prevent this nesting.

With an unchanged IST1 pointer, both C++ bodies place four scratch words
at the same address. All 32 trials overwrite all four outer words and change
12 of the outer's 20 saved-frame words, including two hardware-frame words.
The nested body itself reports intact words. In the other 32 trials, moving
IST1 to separate storage before the exception keeps all outer words and
the saved frame unchanged, while still admitting the nested NMI.

## Root cause

This is the missing case from the
[ordinary queued-NMI control](nmi-queued-ist-reuse.md): accepting a second
request normally waits for the active handler's return, but an exception's
own return can permit delivery before that outer return. Entry context and
stack ownership therefore need to describe the path through exceptions,
rather than infer a non-nesting lifetime from an NMI entry or clear IF.
The separated-storage variant answers this two-level question; it does not
provide a complete protocol for deeper nesting or Linux entry behavior.
[Design P4/P7/P8](../design.md) owns faithful entry and context semantics;
[AGENTS.md](../../AGENTS.md) owns safety and execution evidence. No verifier
change, product gate or native runtime mechanism is introduced.

Both modes switch to a separate reporting stack and halt before attempting
the outer NMI's return. The damaged frame is not repaired or used to claim
successful return. TSS restoration, faulting IRETQ, arbitrary instruction
boundaries, Linux's nested NMI handling, private BPF stacks and timing remain
unmeasured. The next useful question is what the stock private-stack guard
does when an NMI interrupts a compiled invocation that already owns it.

Evidence: `results/px3-nmi-exception-return-20261010-01/`, analyzed by the
prototype README and its neighboring
[576-record CSV](../../experiments/proto/archive/native-abi/nmi-exception-return/measurements.csv).
Native Clang 18.1.3, KVM API 12 on host Linux `6.8.0-124-generic` #124-Ubuntu;
2 MiB supervisor RWX fixture mappings and one retained flat-ELF RWX warning.
No Linux guest, BPF admission/JIT, custom JIT or whole-image run is claimed.

## Options and trade-offs

Reusing a fixed IST top is simple and corrupts live outer state in the measured exception-return path. Selecting separate storage before the exception preserves both invocations in this two-level fixture, at TSS/stack-management effort and machine-state work. It does not implement deeper nesting, restore the TSS pointer or complete the outer return. Avoiding all exceptions inside NMI would require source-level justification and cannot silently change Linux behavior. Waiting for a C++ depth counter to reach zero misses the saved entry frame's lifetime. Faithful entry/context and stack ownership fit [Design P4/P7/P8](../design.md); this native control changes no verifier and measures no runtime cost or compiled handler admission.

## Decision and rule location

[Design Execution and Bootstrap](../design.md) own faithful hardware entry and compiled context semantics. The prototype owns its explicit UD2 recovery, two stack tops and reporting halt; [AGENTS.md](../../AGENTS.md) owns bounded evidence. Ordinary queued-NMI non-nesting cannot be generalized across exception returns. No product gate or coexistence mechanism follows.

## Notice it early

Track actual NMI blocking/pending state, saved RIP/RSP, live locals and saved software/hardware frame words across exception return. Include a retained negative control with a fixed IST top. Stop before using a damaged outer frame, and report that stopped scope explicitly rather than crediting a successful outer return.

## Related lessons

[Queued IST reuse](nmi-queued-ist-reuse.md), [partial-entry root/stack](nmi-partial-entry-stack-and-root.md), [interrupted GS owner](nmi-interrupted-gs-owner.md), [private stack guard](private-stack-entry-guard.md), [execution context](execution-context.md).
