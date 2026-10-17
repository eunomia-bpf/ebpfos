# NMI entry can inherit the other mapped GS owner at kernel privilege

An NMI can enter with IRQs disabled while an interrupted SWAPGS sequence has
GS pointing at another owner. Saved privilege and pointer bounds do not
identify which per-CPU state a GS-relative access will reach.

## What happened

On 2026-10-10 [3ba58b59](https://github.com/eunomia-bpf/ebpfos/commit/3ba58b59) published this boundary control.

The [NMI/GS prototype](../../experiments/proto/archive/native-abi/nmi-swapgs-entry/README.md) runs
one native x86 KVM guest with two mapped self-pointer slots, A/kernel and
B/other. A real vector-2 handler is entered through `KVM_NMI` at four explicit
boundaries around each SWAPGS pair. The host records the stopped registers;
the guest records entry state and checks one delivery per request and GS
restoration after `IRETQ`.

All 256 injections deliver with IF zero and saved CPL zero. Of the 128 entries
that choose their GS swap solely from saved CS privilege, 64 read B when the
intended kernel owner is A. These reads are mapped and do not fault. Another
128 entries select from the actual GS base; all read A, with 64 paired swaps
inside the handler. Both variants restore the interrupted base on all calls.
The final outer base is A, with zero unexpected failures.

Native guest and host compile with Clang 18.1.3; KVM API is 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. No Linux guest image or BPF verifier/JIT runs.
The native flat ELF emits one RWX LOAD-segment warning, retained in the build
log: its raw-image carrier supplies a single writable/executable mapping,
so ELF permissions do not define this guest's access protections. This is
entry-state evidence, not memory-protection or stock admission evidence.

## Root cause

Saved CS answers the privilege at the interrupted instruction. SWAPGS changes
GS ownership without changing that privilege. An NMI at the middle of the
outer pair therefore sees saved CPL zero but active base B. The negative
handler skips its swap and reads the wrong slot successfully. IRQ masking
does not prevent the observed NMI delivery either.

The positive control reads `MSR_GS_BASE` and compares it with the fixture's
known bases. That demonstrates the missing state distinction; it is not a
proposed universal GS predicate, an implementation of Linux's paranoid entry,
or a verifier workaround. A correct entry must also restore the original
state so the interrupted sequence resumes with the base it expects.
[Design P4/P7/P8](../design.md) owns faithful machine/context semantics;
[AGENTS.md](../../AGENTS.md) owns execution evidence and safety rules.

## Options and trade-offs

Saved privilege is cheap to inspect but missed the other GS owner in 64 measured entries. Reading actual base state distinguished the fixture's two known owners and required paired restoration; its instruction cost was not measured. A general Linux entry must also establish page-table and stack state and cannot use this fixture's address comparison as a universal ownership rule. Disabling IRQs does not exclude NMI, and skipping restoration would change the interrupted SWAPGS sequence. Native boundary injection isolates this state mismatch with less compiler work than a full Linux entry; lifting the real entry still needs generic C++ MC rules and compiled execution. These choices fit [Design P1/P4/P7/P8](../design.md), change no stock-verifier semantics, and establish no compiled admission or performance result.

## Decision and rule location

[Design Execution/Bootstrap](../design.md) owns hardware-entry context and KOperation semantics; [AGENTS.md](../../AGENTS.md) owns unchanged stock verification and evidence scope. The observed native control requires active GS state and restoration, not a new product guard or trusted pointer cast.

## Notice it early

Inject a real NMI on both sides of each state change and retain host request plus guest delivery evidence. Give the wrong owner a mapped, distinguishable slot: a fault-only check would miss the 64 successful wrong-owner reads. Record saved CPL, active GS and restored interrupted state independently, as in the cited control.

Requests stop the guest at explicit I/O boundaries before resuming with a
queued NMI. They do not sample arbitrary instruction windows or interrupt
within SWAPGS itself. Both middle points have the same B-active state.
This run has no user privilege transition, CR3 switch, IST stack, recursive
NMI, compiled BPF stack or latency measurement. It extends the
[earlier GS control](swapgs-active-base-state.md), whose own run had no NMI.
The next entry question is preservation of GS ownership together with CR3
and stack selection across an actual user entry.

Raw: `results/px3-nmi-swapgs-entry-20261010-01/`, analyzed by the prototype
README and its neighboring [266-record CSV](../../experiments/proto/archive/native-abi/nmi-swapgs-entry/measurements.csv).
The host requests and handler executions are both retained; injection
requests alone would not establish delivery.

## Related lessons

[Earlier GS ownership](swapgs-active-base-state.md), [SYSCALL mixed machine state](syscall-entry-mixed-machine-state.md), [entry register facts](inline-alternative-input-facts.md), [private-stack guard](private-stack-entry-guard.md).
