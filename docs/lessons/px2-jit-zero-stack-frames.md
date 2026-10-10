# Zero BPF stack storage still produced a machine frame

The [stock JIT call-frame prototype](../../experiments/proto/jit-call-frames/README.md)
loaded and executed three tiny programs in stock Linux KVM on 2026-10-10.
They used no BPF stack storage. The exported x86 JIT bytes nevertheless showed
`push %rbp; mov %rsp,%rbp` and `leave; ret` in every function. The leaf and
dispatcher saved no other registers and reserved no local stack bytes.
Each was 27 bytes, including entry hardening and NOPs. This matches the
unconditional frame setup in the canonical stock JIT's `emit_prologue`.

Adding the dispatcher between the entry and leaf cost a median 6.025 hardware
cycles per iteration over 101 paired rounds of 4,096 calls. Its caller loop
kept the same instruction structure. The caller's `%rbx` and `%r13` saves
occurred once per batch, so counting them as per-call saves would misattribute
the cost. All timed sums matched the native arithmetic oracle. Raw evidence:
`results/proto-jit-call-frames-20261010/`.

Stack-layout reports measure BPF storage, not all machine frame traffic.
Inspect the actual loaded JIT function boundaries before estimating call or
component-splitting cost. Inlining removes a boundary but also changes register
allocation; this control does not separately time frame-pointer operations,
NOPs or hardening instructions. No JIT or verifier change is proposed. The
compiler/performance requirements remain in [design.md](../design.md), and
honest execution evidence remains in [AGENTS.md](../../AGENTS.md).
