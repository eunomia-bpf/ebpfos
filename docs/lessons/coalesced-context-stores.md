# Clang combined byte writes into a wider context store

Source assignments written one byte at a time do not require the compiler to emit byte stores. Adjacent writes can become a wider store that a context-access contract rejects.

## What happened

The June 13 [redirect implementation report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-pass-redirect-implementation.md) reached KVM functional validation, where the modified-kernel verifier rejected clang’s coalesced 8-byte redirect_name store. The historical custom context access rules then accepted bounded 1/2/4/8-byte writes within the output array while keeping inputs read-only. The corrected run `results/phase1/20260613T191523Z-28aebdb8/` passed 24 functional cases. No separate raw path is supplied for the initial rejection. This was a custom program type in the retired namei_ext prototype, not stock acceptance of automatically compiled Linux.

## Root cause

The verifier access contract initially assumed narrower instruction widths than clang actually emitted for the writable output range. The report directly identifies the generated 8-byte store.

## Options and trade-offs

Inspecting and compiling to stores permitted by the existing stock context ABI preserves today’s target, though splitting stores can increase instruction count and requires bounded alignment/range handling. In the historical new program type, defining safe widths within the declared output region repaired that ABI; widening unrelated access or changing stock analyses would be unacceptable today. Volatile byte assignments may inhibit coalescing but change optimization and still need actual emitted-code checks. Linux fidelity, stock admission and performance remain distinct obligations.

## Decision and rule location

The old custom context contract was repaired and retired. [AGENTS.md Safety invariant](../../AGENTS.md) forbids weakening stock admission; [design Compilation/P4](../design.md) owns lowering faithful source into legal stock programs.

## Notice it early

Inspect emitted load/store widths, offsets and alignment at every context boundary. Test optimized output, since source store spelling does not determine machine instruction width.
