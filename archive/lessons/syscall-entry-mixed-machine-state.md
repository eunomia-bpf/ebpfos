# Kernel privilege at SYSCALL entry did not establish GS, page tables or stack

SYSCALL entry is a sequence of machine-state transitions. A post-instruction
kernel privilege level and kernel segment selectors do not establish the
GS-relative memory owner or a kernel-owned stack for an ordinary call.

## What happened

On 2026-10-10 [c5aaffcb](https://github.com/eunomia-bpf/ebpfos/commit/c5aaffcb) published this native entry control.

The [machine-handoff prototype](../../experiments/proto/archive/native-abi/syscall-machine-handoff/analysis.md)
executes 64 actual CPL-3 SYSCALL/SYSRET round trips and an additional terminating
SYSCALL in a minimal native KVM guest. Each tested entry calls the same native
C++ component before handoff, after SWAPGS, and after kernel CR3/RSP selection.
The host records machine registers at each boundary.

All 192 boundaries show CPL 0/CS 8/SS 16, with IF/DF clear. The first stage
still has user GS `0x60000`, user CR3 `0x4000` and user RSP `0x180000`.
SWAPGS selects the kernel virtual base `0x30000` but leaves CR3/RSP unchanged.
The user page-table root maps that address to physical `0x70000`, so this
second stage still reads another owner. Explicit kernel CR3 `0x1000` and RSP
`0x1f0000` selection lets all 64 final calls read the intended kernel page.
The two premature stages each produce 64 deliberate wrong-slot reads.

Both premature components place their four volatile scratch words in user
stack memory. Disassembly shows 40 bytes of stack reservation and four
MOV stores; CALL also stores its return address. Their final samples contain
five changed user-canary words. Once GS/CR3/RSP have been selected, 64 complete
512-byte user-stack comparisons show no further changes. All 64 returns check
user CS/CPL, stack pointer, GS slot and return value; zero unexpected
failures are reported. Final samples are not per-call canary counts.

## Root cause

The hardware transfer changes privilege/selectors without selecting the
fixture's kernel GS, CR3 or RSP. An ordinary native call can therefore write
user memory even though its callee runs at CPL 0. A correct virtual base also
has meaning only under the active page-table root: changing GS without the
page-table handoff can leave a mapped, in-bounds access directed at another
physical object. Segment selection is not stack-storage ownership.

## Options and trade-offs

Calling immediately after privilege transfer is simpler and placed return addresses/locals in user memory in both premature stages. Selecting GS alone avoids the user virtual base but still reaches the wrong physical page under the old CR3. Preserving the source's GS, page-table and stack transitions costs instruction-lifting/context-analysis work and gives the final fixture calls the intended storage. Moving code or granting pointer authority based only on CPL would conceal the measured ownership mismatch. The control deliberately keeps both roots broadly mapped to make wrong-owner accesses observable; stronger isolation, Linux KPTI and NMI during partial handoff require separate controls. No cycle cost or stock BPF admission was measured. Faithful state establishment fits [Design P1/P3/P4/P7/P8](../../docs/design.md); changing verifier rules does not repair the machine-state handoff.

## Decision and rule location

[Design P4/P7/P8](../../docs/design.md) requires faithful entry semantics and typed
context. The compiler must preserve the source's distinct machine-state
transitions before assigning kernel pointer/stack authority to their uses.
This observation adds no verifier rule or product runtime guard.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns the execution evidence and safety invariant.

## Scope

Native guest and host use Clang 18.1.3, KVM API 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. Both page-table roots deliberately share broad
user-accessible RWX mappings. The flat ELF emits one retained RWX link warning;
its raw-image carrier supplies actual guest page permissions. There is no
Linux guest implementation, stock BPF admission/JIT or isolation claim.
The fixture does not preserve every Linux syscall ABI register or test an
unmapped user stack. It includes no Linux KPTI protocol, NMI during handoff,
IST/private BPF stack or latency comparison. The next entry control is an
NMI across the partial GS/CR3/stack states, not a claim that this minimal entry
implements Linux's complete protocol.

## Notice it early

Record each entry transition before its first stack use. Use distinct physical backing for the same GS virtual address under two roots, and inspect CALL plus callee-local stores rather than counting explicit assembly stack switches alone. Verify the interrupted/return state separately. Compare per-call counters with final canary samples; this source reports 64 round trips plus a distinct terminating SYSCALL, not only 64 instructions executed.

Raw: `results/px3-syscall-machine-handoff-20261010-01/`, analyzed by the
prototype README and its neighboring [197-record CSV](../../experiments/proto/archive/native-abi/syscall-machine-handoff/measurements.csv).
## Related lessons

[NMI GS ownership](gs-and-nmi-entry-state.md#nmi-interrupted-gs-owner),
[SWAPGS state](gs-and-nmi-entry-state.md#swapgs-active-base-state) and
[user-memory copy contracts](user-copy-partial-prefix.md).
