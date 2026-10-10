# An overwritten register kept its old pointer alias

A use search treated a register name as though it still held an earlier pointer after a move replaced its value. A later access through that register could therefore be attributed to the wrong producer and trigger an unnecessary pointer substitution. Pointer facts belong to values and must end at overwrites. [August 27 repair](https://github.com/eunomia-bpf/ebpfos/commit/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3).

## What happened

On 2026-08-27 [4b676c9b](https://github.com/eunomia-bpf/ebpfos/commit/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3) repaired the retired Python request packer's `register_result_is_dereferenced` search. It first cleared the destination's alias bit, but the old combined condition for a register move could fall through to the arithmetic case and restore that bit. This happened for an immediate move or a move from an unrelated register when the destination previously aliased the searched result. The repair gave all moves their own branch: only a register move from a tracked source propagated the alias. The patch changes three lines and supplies no dedicated fixture, raw failure or KVM result; its source is the evidence for this defect, rather than an invented executed reproducer. [Whole repair](https://github.com/eunomia-bpf/ebpfos/commit/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3).

The [surrounding historical implementation](https://github.com/eunomia-bpf/ebpfos/blob/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3/tools/component-gen/target_upstream_jit_request.py) used this search when deciding which call results and memory loads to replace with map-pointer projections. It followed branches and selected callees and separately cleared call-clobbered registers. Inference from those consumers: a stale alias could make an unrelated later dereference select an earlier result for substitution. This is a defect in the host packer's value-use analysis, not an observed stock-verifier bug or proof that the historical substitution preserved Linux behavior. The [then-current design](https://github.com/eunomia-bpf/ebpfos/blob/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3/docs/design.md) still described native adapters and migration scaffolding; today's [compilation design](../design.md) excludes that route.

## Root cause

The transfer rule confused a move that replaces the value with arithmetic on the existing value. The fallback tested the old destination bit after the new value should have killed it. The search's branch/call traversal could not compensate for this local value identity error. This differs from [loaded offsets used with an independent pointer](loaded-offset-versus-pointer-value.md): here the original value had already ceased to occupy the register. [Actual transfer-rule change](https://github.com/eunomia-bpf/ebpfos/commit/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3).

## Options and trade-offs

Keeping every destination marked is cheap but invents dependencies and can change source values through the packer's consumers. Clearing every move would avoid stale aliases while losing real copies of a pointer. Killing the destination and propagating only the actual move source repairs this specific error with small analysis effort and no emitted instruction cost; the commit measures no runtime speedup. A current C++ LLVM lowering can use SSA value identities before register allocation, with separate rules for source memory and calls, rather than reconstructing meaning by rewriting bytecode. That costs compiler work and must still establish stock pointer authority and Linux semantics; a correct use search alone proves neither. [Repair and consumers](https://github.com/eunomia-bpf/ebpfos/blob/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3/tools/component-gen/target_upstream_jit_request.py), [design P2–P4](../design.md).

## Decision and rule location

The historical move transfer was repaired. The current rule lives in [Design Compilation, Verification and P4](../design.md): retain the actual source value and prove its uses through compiler lowering. [AGENTS.md](../../AGENTS.md) forbids structure-hiding bytecode repairs. The recorded overwrite defect is resolved in its historical scope; complete source pointer flow and admission remain **open**, as recorded by the [pointer-memory lesson](loaded-pointer-is-scalar.md).

## Notice it early

Compare a real register copy with an immediate overwrite and a copy from an unrelated register before a later memory access. Include a copy to another register that remains live after the original is overwritten. These are proposed compiler controls inferred from the repaired transfer rule, not historical executions; inspect value identities as well as the register used by the eventual dereference. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3).
