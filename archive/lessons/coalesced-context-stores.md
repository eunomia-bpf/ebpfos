# Clang combined byte writes into a wider context store

Source assignments written one byte at a time do not require the compiler to emit byte stores. Adjacent writes can become a wider store that a context-access contract rejects.

## What happened

The June 13 [redirect implementation report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-pass-redirect-implementation.md) reached KVM functional validation, where the modified-kernel verifier rejected clang’s coalesced 8-byte redirect_name store. The historical custom context access rules then accepted bounded 1/2/4/8-byte writes within the output array while keeping inputs read-only. The corrected run `results/phase1/20260613T191523Z-28aebdb8/` passed 24 functional cases. No separate raw path is supplied for the initial rejection. This was a custom program type in the retired namei_ext prototype, not stock acceptance of automatically compiled Linux.

The whole policy at [b3f3e450](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/bpf/policies/redirect_alias.bpf.c) makes the mismatch concrete: the lookup path assigns the nine characters of `tool.real` to successive array elements, while readdir assigns the four characters of `tool`. These ordinary byte assignments permit compiler combination; the actual eight-byte selection is the [implementation report's observation](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-pass-redirect-implementation.md), not a disassembly reproduced by this workstream. The [BPF-local header](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/bpf/include/namei_ext.h) declares a 64-byte output array. The [whole ABI fixture](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/tests/abi/namei_ext_abi.c) asserts output-length offset 88, reserved offset 92, array offset 96 and total context size 160. Layout agreement alone does not establish that the emitted store width is legal.

The original report at b3f3e450 names the earlier `20260613T190520Z-f0ac9710` run. [99e27e95's complete report update](https://github.com/eunomia-bpf/ebpfos/commit/99e27e95e3ac14ff2b86da206668e49df956850b) replaces it with the clean `20260613T191523Z-28aebdb8` result and records parent source 006b05e3 and modified kernel 31a33d22. Its 24 passing cases include attach rejection and alias operations; they are a functional-suite total, not 24 distinct context-width controls. The original rejection stream and generated policy disassembly were not recovered in this audit. The old kernel commit cannot be read from the current kernel checkout, so the specific width/bounds checker remains attributed to the report rather than independently inspected source.

## Root cause

The verifier access contract initially assumed narrower instruction widths than clang actually emitted for the writable output range. The report directly identifies the generated 8-byte store.

## Options and trade-offs

Inspecting and compiling to stores permitted by the existing stock context ABI preserves today’s target, though splitting stores can increase instruction count and requires bounded alignment/range handling. In the historical new program type, defining safe widths within the declared output region repaired that ABI; widening unrelated access or changing stock analyses would be unacceptable today. Volatile byte assignments may inhibit coalescing but change optimization and still need actual emitted-code checks. Linux fidelity, stock admission and performance remain distinct obligations.

The repaired historical contract covers a store only within its declared writable output region; permission for an eight-byte write there does not permit a write spanning the reserved word or a read-only input. The [then-current design](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/phase1_design.md) separately requires validating the resulting component name: legal context access does not make slash/NUL, dot names or unsupported create redirects valid. These are distinct memory-access and OS-action obligations, both stated by that design/report.

For today's compiler, splitting an access is available only where it preserves the source's observable memory behavior; doing so indiscriminately to atomics, volatile accesses or device memory needs a separate argument. That limitation is inferred from [P4 and the current memory model](../../docs/design.md), not a measured negative case here. Keeping a permitted wider store can reduce static operations, while forcing narrower stores or volatile spelling can cost code quality; this record supplies no paired emitted-code totals or timing to quantify the cost. [Source alignment versus verifier storage](source-alignment-versus-verifier-storage.md) describes the separate alignment obligation. Neither choice authorizes restoring this retired custom program type or changing stock verifier analyses.

## Decision and rule location

The old custom context contract was repaired and retired. [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids weakening stock admission; [design Compilation/P4](../../docs/design.md) owns lowering faithful source into legal stock programs.

## Notice it early

Inspect emitted load/store widths, offsets and alignment at every context boundary. Test optimized output, since source store spelling does not determine machine instruction width. For the next diagnostic, inspect the whole access span against writable-field boundaries and keep the first rejected instruction. Boundary-crossing controls would test this contract more directly than the historical suite total; none was executed by this workstream.
