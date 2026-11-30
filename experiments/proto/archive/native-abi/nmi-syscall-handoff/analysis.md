# NMI handling during a partial SYSCALL handoff

Question: is selecting kernel GS sufficient when an NMI interrupts a syscall
entry that still has user page tables or a user stack? What changes when the
hardware entry selects an IST stack and the handler selects kernel CR3?

Setup: a minimal native x86 KVM guest makes 64 CPL-3 SYSCALL/SYSRET round trips,
then one terminating reporting SYSCALL. The host injects actual `KVM_NMI`s at
four explicit CPL-0 boundaries per tested entry: before SWAPGS, after SWAPGS,
after kernel CR3 selection, and after kernel RSP selection. There are 32
round trips per mode / 32 NMIs per stage. IF/DF are clear throughout; tested
user flags already start clear. Native assembly preserves the interrupted
registers and calls a C++ NMI body with four volatile stack words and a GS read.
The outer entry makes no ordinary call before the handoff.

Mode 0 normalizes GS from its actual MSR base, leaves CR3 unchanged and uses
the interrupted stack (IDT IST field zero). Mode 1 also selects kernel CR3
and uses hardware IST1 from a loaded 64-bit TSS; its stack top is `0x1e0000`.
Both restore original GS/CR3 and return through `IRETQ`. The IDT, GDT, TSS,
entry code and IST stack are mapped identically under both page-table roots.
These are fixture predicates and native entries, not Linux's paranoid entry.

As in the preceding handoff control, virtual kernel GS `0x30000` maps physical
`0x70000` under user CR3 `0x4000`, and physical `0x30000` under kernel CR3
`0x1000`. User GS is `0x60000`. User RSP is `0x180000`; kernel RSP `0x1f0000`.
A user loop initializes 512 bytes below its RSP before each syscall. The host
snapshots those exact bytes before injection and compares after NMI return,
without calling measurement code on the interrupted stack.

Result: one real KVM run delivers **256 NMIs**, eight 32-call handler cells
and **64 successful user returns**, with zero unexpected failures:

| Interrupted stage | Original GS/root/stack | GS-only wrong reads | GS-only scratch | GS-only changed user bytes per NMI | IST + kernel CR3 |
|---|---|---:|---|---:|---|
| Before SWAPGS | User/user/user | 32 | User | 208 | 32 correct reads; IST scratch; 0 changed bytes |
| After SWAPGS | Kernel/user/user | 32 | User | 7 | 32 correct reads; IST scratch; 0 changed bytes |
| After CR3 selection | Kernel/kernel/user | 0 | User | 8 | 32 correct reads; IST scratch; 0 changed bytes |
| After RSP selection | Kernel/kernel/kernel | 0 | Kernel | 0 | 32 correct reads; IST scratch; 0 changed bytes |

GS-only handling makes 64 wrong-page reads and places scratch on the user
stack in 96 entries. Its first NMI changes 208 bytes / 26 canary words; later
NMIs overwrite some of that same region. Counts 7/8 are byte differences
from the preceding snapshot, not total store sizes. The fourth NMI changes
no user bytes even though the region remains dirty from the first three.
The source/disassembly includes a hardware frame, 15 saved GPRs, a native CALL
and C++ stack words; the observed differences do not isolate their individual
contributions or prove that no other address was written.

All 128 IST-plus-CR3 entries read the intended kernel page and place scratch
on IST1; all 128 host comparisons show zero changed user bytes. Every paired
host observation restores GS, CR3, RSP and CS/SS; IF/DF remain clear. The body
records original frame state and actual root/stack. All user returns check
CS/CPL, RSP, GS slot and the return value. The 32 positive user loops additionally
check all 512 canary bytes after the full round trip. Negative effects are
expected observations, not hidden failures.

What it teaches: correct GS selection does not establish the page-table or
stack owner. A same-privilege NMI can create its hardware frame and save state
on a user stack before an ordinary handler body runs. Stack ownership must be
established at the appropriate entry point; moving it only before C++ cannot
undo preceding writes. The IST/CR3 variant succeeds in this deliberately shared
mapping setup. See the [lesson](../../../../../archive/lessons/gs-and-nmi-entry-state.md#nmi-partial-entry-stack-and-root).

Scope: native C++/assembly with Clang 18.1.3; KVM API 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. Broad user-accessible RWX guest mappings make
this no isolation test. One flat-ELF RWX LOAD-segment warning is retained.
No Linux guest, BPF verifier/JIT, custom JIT, canonical IR/BTF/image copy or
whole-image batch. Explicit I/O boundaries are not random arrivals or
interruptions within an instruction. The run does not model Linux KPTI,
unmapped entry state, recursive NMI/IST reuse, every Linux ABI register,
private BPF stacks, transient flags or operation latency.

Raw: `results/px3-nmi-syscall-handoff-20261010-01/` retains compressed guest
ELF/flat binary, KVM host, build/disassembly and execution logs, commands and
summary. This README analyzes the run; neighboring [measurements.csv](measurements.csv)
commits all 522 records (58,454 bytes): 256 injection/return pairs, eight body
cells, guest verdict and host counts. Numeric fields are decimal. Body value
fields are final samples; counters and host snapshots cover every NMI. Raw
remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/nmi-syscall-handoff/run.py --out results/<new-run>`.
