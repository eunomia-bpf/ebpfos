# Gs and nmi entry state

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="swapgs-active-base-state"></a>
<a id="swapgs-active-base-state--kernel-privilege-did-not-identify-the-active-gs-base"></a>
# Kernel privilege did not identify the active GS base

An entry contract cannot infer the active GS owner solely from kernel privilege. An extra SWAPGS may select another mapped base at the same privilege, keeping accesses in bounds while directing them to the wrong state.

<a id="swapgs-active-base-state--what-happened"></a>
## What happened

The [October 13 GS-family check/CSVs](../../experiments/p-asm-files/native-gsbase-20261013.md)
finds the same context requirement at the native boundary: the private
`__rdgsbase_inactive`/`__wrgsbase_inactive` bodies have ordinary scalar/void
prototypes but require IRQs disabled and CPU-feature selection. The original
public read/write functions and `current_save_fsgs` supply those guards.
The retained ELF keeps both SWAPGS instructions in each private body; both
KVM boots report FSGSBASE=1, FRED=0 and XenPV=0. All 4,096 compiled observations
match the separate native oracle's GS values and restoration/IF guards.
Raw `results/p-native-gsbase-20261013/` retains source, machine readback and
both guest outputs. This does not establish asynchronous NMI/entry behavior
or permit dereferencing a returned scalar GS value. Private calls from
`__switch_to` still need their original context boundary.

On 2026-10-10 [92d811e2](https://github.com/eunomia-bpf/ebpfos/commit/92d811e2) ran a minimal ring-0 KVM guest with two mapped self-pointer slots. Sixty-four native SWAPGS instructions alternated GS reads between the bases with zero mismatches; CPL stayed zero and the final base matched the initial one. [The report](../experiments/proto/archive/native-abi/swapgs-entry-state/README.md) and `results/px3-swapgs-20261010-01/` retain instruction, build and disassembly logs.

Nine warm batches measured a median 48.807 virtual TSC ticks per pair. These are neither core cycles nor product JIT costs. The control ran no BPF verifier and injected no real interrupt or NMI; this workstream did not repeat it.

<a id="swapgs-active-base-state--root-cause"></a>
## Root cause

SWAPGS toggles active machine state independently of privilege. Treating mappedness and CPL as ownership facts loses that state distinction.

<a id="swapgs-active-base-state--options-and-trade-offs"></a>
## Options and trade-offs

Inferring GS ownership from CPL is cheap but fails this control. Explicit active-base/context state requires entry compiler and KOperation contracts, particularly around interrupted entry sequences, and preserves Linux’s actual owner selection. Extra swaps would add instruction cost and can change semantics. P7/P8 require a sound context contract plus real entry/nesting evidence; the isolated control establishes no stock admission or complete entry implementation.

<a id="swapgs-active-base-state--decision-and-rule-location"></a>
## Decision and rule location

[Design P7/P8](../../docs/design.md) owns entry/context correctness; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires truthful machine and verifier evidence. The prototype demonstrates the need for active-state reasoning without adding an admission policy.

<a id="swapgs-active-base-state--notice-it-early"></a>
## Notice it early

Test both mapped bases at the same CPL, and distinguish active GS state from privilege in entry invariants. Actual NMI/user entry still needs separate evidence.

<a id="swapgs-active-base-state--related-lessons"></a>
## Related lessons

[percpu pointer cpu identity](percpu-pointer-cpu-identity.md), [execution context](../../docs/dev/lessons/execution-context.md), [koperation scalar and irq token](koperation-scalar-and-irq-token.md).


<a id="nmi-interrupted-gs-owner"></a>
<a id="nmi-interrupted-gs-owner--nmi-entry-can-inherit-the-other-mapped-gs-owner-at-kernel-privilege"></a>
# NMI entry can inherit the other mapped GS owner at kernel privilege

An NMI can enter with IRQs disabled while an interrupted SWAPGS sequence has
GS pointing at another owner. Saved privilege and pointer bounds do not
identify which per-CPU state a GS-relative access will reach.

<a id="nmi-interrupted-gs-owner--what-happened"></a>
## What happened

On 2026-10-10 [3ba58b59](https://github.com/eunomia-bpf/ebpfos/commit/3ba58b59) published this boundary control.

The [NMI/GS prototype](../../experiments/proto/archive/native-abi/nmi-swapgs-entry/analysis.md) runs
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

<a id="nmi-interrupted-gs-owner--root-cause"></a>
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
[Design P4/P7/P8](../../docs/design.md) owns faithful machine/context semantics;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence and safety rules.

<a id="nmi-interrupted-gs-owner--options-and-trade-offs"></a>
## Options and trade-offs

Saved privilege is cheap to inspect but missed the other GS owner in 64 measured entries. Reading actual base state distinguished the fixture's two known owners and required paired restoration; its instruction cost was not measured. A general Linux entry must also establish page-table and stack state and cannot use this fixture's address comparison as a universal ownership rule. Disabling IRQs does not exclude NMI, and skipping restoration would change the interrupted SWAPGS sequence. Native boundary injection isolates this state mismatch with less compiler work than a full Linux entry; lifting the real entry still needs generic C++ MC rules and compiled execution. These choices fit [Design P1/P4/P7/P8](../../docs/design.md), change no stock-verifier semantics, and establish no compiled admission or performance result.

<a id="nmi-interrupted-gs-owner--decision-and-rule-location"></a>
## Decision and rule location

[Design Execution/Bootstrap](../../docs/design.md) owns hardware-entry context and KOperation semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock verification and evidence scope. The observed native control requires active GS state and restoration, not a new product guard or trusted pointer cast.

<a id="nmi-interrupted-gs-owner--notice-it-early"></a>
## Notice it early

Inject a real NMI on both sides of each state change and retain host request plus guest delivery evidence. Give the wrong owner a mapped, distinguishable slot: a fault-only check would miss the 64 successful wrong-owner reads. Record saved CPL, active GS and restored interrupted state independently, as in the cited control.

Requests stop the guest at explicit I/O boundaries before resuming with a
queued NMI. They do not sample arbitrary instruction windows or interrupt
within SWAPGS itself. Both middle points have the same B-active state.
This run has no user privilege transition, CR3 switch, IST stack, recursive
NMI, compiled BPF stack or latency measurement. It extends the
[earlier GS control](gs-and-nmi-entry-state.md#swapgs-active-base-state), whose own run had no NMI.
The next entry question is preservation of GS ownership together with CR3
and stack selection across an actual user entry.

Raw: `results/px3-nmi-swapgs-entry-20261010-01/`, analyzed by the prototype
README and its neighboring [266-record CSV](../../experiments/proto/archive/native-abi/nmi-swapgs-entry/measurements.csv).
The host requests and handler executions are both retained; injection
requests alone would not establish delivery.

<a id="nmi-interrupted-gs-owner--related-lessons"></a>
## Related lessons

[Earlier GS ownership](gs-and-nmi-entry-state.md#swapgs-active-base-state), [SYSCALL mixed machine state](syscall-entry-mixed-machine-state.md), [entry register facts](inline-alternative-input-facts.md), [private-stack guard](private-stack-entry-guard.md).


<a id="nmi-partial-entry-stack-and-root"></a>
<a id="nmi-partial-entry-stack-and-root--normalizing-gs-in-an-nmi-did-not-normalize-the-page-tables-or-stack"></a>
# Normalizing GS in an NMI did not normalize the page tables or stack

An NMI that interrupts partial syscall entry needs separate GS, page-table
and stack facts. Fixing its GS base while retaining an interrupted user root
can still reach another physical object; retaining the user stack also lets
entry state and ordinary compiled locals overwrite user bytes.

<a id="nmi-partial-entry-stack-and-root--what-happened"></a>
## What happened

On 2026-10-10 [3ce6d537](https://github.com/eunomia-bpf/ebpfos/commit/3ce6d537) published this bounded native entry control. This lesson reviews its evidence; it does not rerun it.

The [partial-entry NMI prototype](../../experiments/proto/archive/native-abi/nmi-syscall-handoff/analysis.md)
executes 64 native CPL-3 SYSCALL/SYSRET round trips plus a terminating reporting
SYSCALL. Actual KVM NMIs enter at four CPL-0 boundaries per tested entry:
before SWAPGS, after SWAPGS, after CR3 selection, and after RSP selection.
There are 32 trials per mode, 256 delivered NMIs, and zero unexpected failures.

A GS-only handler with IST disabled makes 64 wrong-page reads at the two
user-root stages and places its scratch words on the user stack in 96
entries. The kernel-root/user-stack stage reads the right page but still
writes user memory. Host snapshots show 208 changed user bytes at the first
NMI, then 7 and 8 changed bytes at the following partial stages, on every
trial. The final kernel-stack stage makes no further user changes; it does
not erase preceding writes. Byte differences do not measure store lengths.

A second mode selects kernel CR3 and hardware IST1 in addition to normalizing
GS. All 128 calls read the correct page and use the IST stack; all host
before/after comparisons show zero changed user bytes. GS, CR3, RSP and CS/SS
match the interrupted boundary after all 256 returns; IF/DF remain clear.
The 32 positive user loops also check the complete 512-byte canary after
returning to CPL 3. Original frame state and actual root/stack are recorded.

<a id="nmi-partial-entry-stack-and-root--root-cause"></a>
## Root cause

Saved privilege is already CPL 0 at all boundaries, including those whose
RSP still names user storage. With IST disabled the hardware frame and
assembly's saved registers use that stack before C++ can run. Selecting a
new stack immediately before an ordinary call would leave the preceding
writes intact. Configured IST selection supplies the entry stack earlier.

The two roots map the kernel GS virtual address to different physical pages.
GS-only normalization therefore does not restore its intended data owner
until the active root is also appropriate. The handler must then restore
the interrupted GS/root/stack state so the outer handoff can resume.

This fixture maps the IDT, GDT, TSS, entry code and IST stack in both roots.
Its success is conditional on that setup, not a test of unmapped entry state
or a proof that arbitrary stack/root changes are safe. The two positive
changes are tested together; stage distinctions expose the independent root
and stack errors without establishing every possible transition ordering.
[Design P4/P7/P8](../../docs/design.md) owns faithful entry/context semantics;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns the safety invariant and execution evidence.
No new product admission rule or runtime gate is added.

<a id="nmi-partial-entry-stack-and-root--scope-and-evidence"></a>
## Scope and evidence

Native guest/host use Clang 18.1.3, KVM API 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. Broad guest RWX/user mappings and one retained
flat-ELF RWX link warning are fixture limitations. No Linux guest entry,
stock BPF admission/JIT, private BPF stack, isolation, complete syscall ABI
preservation or timing is measured. Injection is at explicit I/O boundaries;
there is no recursive NMI, interrupted instruction or general entry proof.
A useful next question is whether queued NMI delivery can reuse an IST stack
before the previous handler returns.

Raw: `results/px3-nmi-syscall-handoff-20261010-01/`, analyzed by the prototype
README with its neighboring [522-record CSV](../../experiments/proto/archive/native-abi/nmi-syscall-handoff/measurements.csv).
<a id="nmi-partial-entry-stack-and-root--options-and-trade-offs"></a>
## Options and trade-offs

GS-only normalization is small and leaves the observed root/stack errors. Switching a stack immediately before C++ avoids later locals on the old stack but cannot undo the hardware frame and register saves already written there. Hardware IST selection establishes a configured entry stack earlier; selecting kernel CR3 also supplies the intended GS translation. Both need reachable entry code/tables and exact restoration of the interrupted state, with assembly/compiler effort and machine-operation cost. The combined positive mode tests those two changes together; it does not select every possible ordering or measure latency. Trusting CPL 0 to supply all ownership facts changes Linux entry behavior. The faithful option fits [Design P4/P7/P8](../../docs/design.md) and unchanged stock semantics, but this native control admits no compiled handler.

<a id="nmi-partial-entry-stack-and-root--decision-and-rule-location"></a>
## Decision and rule location

[Design Execution and Bootstrap](../../docs/design.md) own typed hardware entry and faithful machine state; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns actual execution evidence. The prototype owns its explicit known-base/root/IST fixture. No new product rule, native coexistence mechanism or gate is added; compiled entry, private BPF stack and recursive-NMI handling remain open.

<a id="nmi-partial-entry-stack-and-root--notice-it-early"></a>
## Notice it early

Record actual GS, translation root and stack separately at each handoff boundary. Inspect where the hardware frame and register saves land before a C++ call, then compare exact user bytes before/after entry. Test restoration as well as the handler's own read, and retain shared-mapping and RWX limitations.

<a id="nmi-partial-entry-stack-and-root--related-lessons"></a>
## Related lessons

[SYSCALL machine state](syscall-entry-mixed-machine-state.md), [interrupted GS ownership](gs-and-nmi-entry-state.md#nmi-interrupted-gs-owner), [typed execution context](../../docs/dev/lessons/execution-context.md).


<a id="nmi-exception-return-live-stack"></a>
<a id="nmi-exception-return-live-stack--an-exception-return-admitted-another-nmi-onto-a-live-ist-stack"></a>
# An exception return admitted another NMI onto a live IST stack

NMI blocking is not a lifetime guarantee for the outer handler's stack across exception returns. A second NMI can choose the same IST storage while the first handler's locals and saved frame are still live, even with ordinary interrupts disabled.

<a id="nmi-exception-return-live-stack--what-happened"></a>
## What happened

On 2026-10-10 [091fff3d](https://github.com/eunomia-bpf/ebpfos/commit/091fff3d) published this native two-level control. This lesson reviews the reported evidence rather than rerunning it.

NMI blocking did not protect the complete lifetime of a native NMI handler
that took and returned from another exception. The
[exception-return prototype](../../experiments/proto/archive/native-abi/nmi-exception-return/analysis.md)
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

<a id="nmi-exception-return-live-stack--root-cause"></a>
## Root cause

This is the missing case from the
[ordinary queued-NMI control](nmi-queued-ist-reuse.md): accepting a second
request normally waits for the active handler's return, but an exception's
own return can permit delivery before that outer return. Entry context and
stack ownership therefore need to describe the path through exceptions,
rather than infer a non-nesting lifetime from an NMI entry or clear IF.
The separated-storage variant answers this two-level question; it does not
provide a complete protocol for deeper nesting or Linux entry behavior.
[Design P4/P7/P8](../../docs/design.md) owns faithful entry and context semantics;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns safety and execution evidence. No verifier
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

<a id="nmi-exception-return-live-stack--options-and-trade-offs"></a>
## Options and trade-offs

Reusing a fixed IST top is simple and corrupts live outer state in the measured exception-return path. Selecting separate storage before the exception preserves both invocations in this two-level fixture, at TSS/stack-management effort and machine-state work. It does not implement deeper nesting, restore the TSS pointer or complete the outer return. Avoiding all exceptions inside NMI would require source-level justification and cannot silently change Linux behavior. Waiting for a C++ depth counter to reach zero misses the saved entry frame's lifetime. Faithful entry/context and stack ownership fit [Design P4/P7/P8](../../docs/design.md); this native control changes no verifier and measures no runtime cost or compiled handler admission.

<a id="nmi-exception-return-live-stack--decision-and-rule-location"></a>
## Decision and rule location

[Design Execution and Bootstrap](../../docs/design.md) own faithful hardware entry and compiled context semantics. The prototype owns its explicit UD2 recovery, two stack tops and reporting halt; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded evidence. Ordinary queued-NMI non-nesting cannot be generalized across exception returns. No product gate or coexistence mechanism follows.

<a id="nmi-exception-return-live-stack--notice-it-early"></a>
## Notice it early

Track actual NMI blocking/pending state, saved RIP/RSP, live locals and saved software/hardware frame words across exception return. Include a retained negative control with a fixed IST top. Stop before using a damaged outer frame, and report that stopped scope explicitly rather than crediting a successful outer return.

<a id="nmi-exception-return-live-stack--related-lessons"></a>
## Related lessons

[Queued IST reuse](nmi-queued-ist-reuse.md), [partial-entry root/stack](gs-and-nmi-entry-state.md#nmi-partial-entry-stack-and-root), [interrupted GS owner](gs-and-nmi-entry-state.md#nmi-interrupted-gs-owner), [private stack guard](private-stack-entry-guard.md), [execution context](../../docs/dev/lessons/execution-context.md).


<!-- End of merged records. -->
