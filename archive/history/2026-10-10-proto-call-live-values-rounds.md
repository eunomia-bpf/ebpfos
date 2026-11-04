# Call live values — retained report

Commands retain their original repository working-directory context.

## Original README

# Live values across a BPF call

**Question.** How do 0, 2, 4, 8 and 16 input values needed after a direct call
affect LLVM's spills, BPF stack storage and stock JIT cycles?

**Setup.** One real KVM guest, one vCPU, `-cpu host`; canonical stock Linux
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage` (source `2d3e88d9f`,
guest reports 7.1.8), Clang/LLVM 18.1.3, BPF v3, `-O2`. Ten small programs
compare inline and called versions of the same unsigned arithmetic. Each
iteration reads N volatile 64-bit inputs, obtains `i ^ 1` while writing an
observable field, then mixes every input into that result. Inputs must remain
available after the call. Callers compile with an opaque, effectful declaration;
the real callee is linked before code generation, without another optimization
pass. This measures a boundary where the caller lacks the callee's effects.

The C++ harness rotates pairs and alternates their order over 101 rounds of
1,024 iterations. Every one of the 1,010 timed batch sums, and the callee's last
written value, matched the native unsigned-arithmetic oracle. Hardware cycles
include task user/kernel execution, exclude the hypervisor, and subtract an
unattached `getpid` baseline. Paired differences cancel that baseline. Virtual
TSC ticks are separate. All ten entries loaded with unchanged verifier limits.

**Result (2026-10-10).**

| Live inputs | Inline cycles | Called cycles | Paired extra cycles | Called BPF stack bytes | Spill stores/loads per iteration |
|---|---:|---:|---:|---:|---:|
| 0 | 4.640 | 8.642 | 4.073 | 0 | 0/0 |
| 2 | 6.469 | 11.612 | 4.992 | 0 | 0/0 |
| 4 | 7.525 | 14.493 | 6.999 | 16 | 2/2 |
| 8 | 12.326 | 18.601 | 6.195 | 48 | 6/6 |
| 16 | 30.527 | 40.520 | 9.989 | 120 | 15/15 |

Every inline version used zero BPF stack bytes. At four inputs, the loop index
and running sum already occupy two of BPF's four preserved registers, leaving
two inputs in registers and two spilled. At sixteen inputs, LLVM also keeps
the input address in a preserved register and spills the sum: fourteen input
slots plus one sum slot. The emitted JIT confirms task-stack storage at 16/48
bytes, but private storage at 120 bytes. The latter uses `%r9` as its private
stack pointer and adds `push %r9; call; pop %r9` per iteration.

**What it teaches.** Source input count alone does not determine spilling;
loop state and retained addresses also consume registers. Stack size alone
does not specify the stock JIT's stack mode or all its machine stack traffic.
The extra cycles are not monotonic with spill count: inline scheduling,
dependency chains, code layout and stack mode differ. These are complete
call-boundary costs for this fixture, not isolated spill-instruction prices
or whole-kernel performance. Frequency and scheduling remain host controlled.

**Raw path.** `results/proto-call-live-values-shared-20261010/` contains
compressed compiler commands, LLVM stack metadata, BPF object/disassembly,
exact JIT function bytes/disassembly, KVM serial/output, 1,010 timing samples
and result JSON (about 1.8 MiB). Canonical inputs were read in place.
`results/proto-call-live-values-20261010/` retains the initial setup failure:
the harness assumed separate globals' order; emitted ELF placed them differently.
The final fixture and harness share [one structure](../../experiments/proto/archive/performance/call-live-values/shared.h) instead.

```sh
python3 experiments/proto/archive/performance/call-live-values/run.py --out results/proto-call-live-values-NEW
```

Next question: how much call-boundary work can LLVM recover when the same
real callee's body and field effects are visible before optimization?
