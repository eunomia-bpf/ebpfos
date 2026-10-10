# An exception return admitted another NMI onto a live IST stack

NMI blocking did not protect the complete lifetime of a native NMI handler
that took and returned from another exception. The
[exception-return prototype](../../experiments/proto/nmi-exception-return/README.md)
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
[576-record CSV](../../experiments/proto/nmi-exception-return/measurements.csv).
Native Clang 18.1.3, KVM API 12 on host Linux `6.8.0-124-generic` #124-Ubuntu;
2 MiB supervisor RWX fixture mappings and one retained flat-ELF RWX warning.
No Linux guest, BPF admission/JIT, custom JIT or whole-image run is claimed.
