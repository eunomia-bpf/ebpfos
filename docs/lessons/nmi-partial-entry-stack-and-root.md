# Normalizing GS in an NMI did not normalize the page tables or stack

An NMI that interrupts partial syscall entry needs separate GS, page-table
and stack facts. Fixing its GS base while retaining an interrupted user root
can still reach another physical object; retaining the user stack also lets
entry state and ordinary compiled locals overwrite user bytes.

## What happened

On 2026-10-10 [3ce6d537](https://github.com/eunomia-bpf/ebpfos/commit/3ce6d537) published this bounded native entry control. This lesson reviews its evidence; it does not rerun it.

The [partial-entry NMI prototype](../../experiments/proto/archive/native-abi/nmi-syscall-handoff/README.md)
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
[Design P4/P7/P8](../design.md) owns faithful entry/context semantics;
[AGENTS.md](../../AGENTS.md) owns the safety invariant and execution evidence.
No new product admission rule or runtime gate is added.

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
## Options and trade-offs

GS-only normalization is small and leaves the observed root/stack errors. Switching a stack immediately before C++ avoids later locals on the old stack but cannot undo the hardware frame and register saves already written there. Hardware IST selection establishes a configured entry stack earlier; selecting kernel CR3 also supplies the intended GS translation. Both need reachable entry code/tables and exact restoration of the interrupted state, with assembly/compiler effort and machine-operation cost. The combined positive mode tests those two changes together; it does not select every possible ordering or measure latency. Trusting CPL 0 to supply all ownership facts changes Linux entry behavior. The faithful option fits [Design P4/P7/P8](../design.md) and unchanged stock semantics, but this native control admits no compiled handler.

## Decision and rule location

[Design Execution and Bootstrap](../design.md) own typed hardware entry and faithful machine state; [AGENTS.md](../../AGENTS.md) owns actual execution evidence. The prototype owns its explicit known-base/root/IST fixture. No new product rule, native coexistence mechanism or gate is added; compiled entry, private BPF stack and recursive-NMI handling remain open.

## Notice it early

Record actual GS, translation root and stack separately at each handoff boundary. Inspect where the hardware frame and register saves land before a C++ call, then compare exact user bytes before/after entry. Test restoration as well as the handler's own read, and retain shared-mapping and RWX limitations.

## Related lessons

[SYSCALL machine state](syscall-entry-mixed-machine-state.md), [interrupted GS ownership](nmi-interrupted-gs-owner.md), [typed execution context](execution-context.md).
