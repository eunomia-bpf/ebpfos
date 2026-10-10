# A direct-call baseline can include different tail-call optimization

The recorded failure or scope limit shows why a direct-call baseline can include different tail-call optimization.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

In the closed-dispatch KVM prototype, native Clang emitted tail jumps for both
direct dispatch and function-pointer dispatch; BPF kept the dispatcher's
call/return pair. Raw: `results/proto-closed-dispatch-uniform-20261010/` native
disassembly and timing archives. A call-cost comparison must report that
compiler difference rather than attribute the entire gap to register or
instruction quality; the fixture now uses identical XOR work in every target.

The follow-up [native tail-call control](../../experiments/proto/native-sibling-calls/README.md)
measured both native variants in the same stock KVM guest. Disabling sibling
calls added a median 3.003 hardware cycles per direct dispatch and
2.001/1.985/2.058 cycles for indirect dispatch over 2/8/64 targets. There were
101 alternating pairs of 4,096 calls per case; all 256 byte inputs and batch
sums matched. Disassembly shows the extra stack-alignment push/pop and
call/return instead of a jump. Raw:
`results/proto-native-sibling-calls-20261010/`.

This measures a native call-structure cost, not the benefit of an unimplemented
BPF optimization. Subtracting it from an earlier guest's BPF/native gap would
mix measurement windows. Keep the faithful native baseline and use paired
controls to explain its emitted structure.

## Root cause

The compared compilers used different call/return structures despite similar C dispatch.

## Options and trade-offs

Native tail jumps are legitimate optimization and should remain in a faithful baseline, but the resulting gap cannot all be attributed to instruction quality. Controlled identical target work plus disassembly costs measurement effort and isolates call shape. Stock JIT and source semantics stay unchanged; bounded timing supports P6 diagnostics, not whole-kernel speed.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Disassemble both baselines and report tail calls, wrapper work and per-target workload.

## Related lessons

[performance attribution](performance-attribution.md), [indirect callx](indirect-callx.md).
