# An immediate port instruction does not read DX

Sharing a port-operation lowering between register and immediate encodings must not invent a source register dependency. Immediate IN/OUT selects its port from the instruction's byte operand; requiring DX to be initialized loses valid Linux bodies, while changing live RDX changes their semantics. Accumulator width and flags remain separate obligations. [Scoped report](../../experiments/p-asm-files/BATCH.md).

## What happened

On 2026-10-10 [529b1782](https://github.com/eunomia-bpf/ebpfos/commit/529b17822c767e1a4b496d7064ed6667549f89dd) extended the MC lifter from `IN*rr`/`OUT*rr` to `IN*ri`/`OUT*ir` for 8/16/32-bit operations. The immediate supplies an unsigned byte port to the existing KOperation ABI, without reading/writing source DX. MC signed spellings −128…255 preserve their byte representation; 256, unsupported prefixes, missing descriptors and unavailable source operands remain excluded. [Patch and host controls](https://github.com/eunomia-bpf/ebpfos/commit/529b17822c767e1a4b496d7064ed6667549f89dd).

The [CSV](../../experiments/p-asm-files/immediate-ports-20261010.csv) retains 29 canonical first-failure originals and one generated callback excluded from this cohort. Twenty-seven originals newly compile; `default_get_nmi_reason`, `i8259A_shutdown`, `rtc_cmos_write` and `rtc_cmos_read` independently admit at 5/9/11/10 instructions. Twenty-three newly compiled originals still stop on data bindings; `native_io_delay` lacks source AL and emergency restart needs LIDT context. The four admissions are load-only. All-120 MC remains 34 definitions/47 aliases/39 unavailable plus one call-context definition, with 79 inline bindings and no lost definitions. WK attribution remains pending. [Analysis](../../experiments/p-asm-files/BATCH.md).

The representative family matches 1,024 separate native/BPF KVM pairs against QEMU's existing port test device, covering both encodings, live RDX, partial accumulator writes, flags and neighboring bytes. Stock admission processes 916 instructions; fifteen host methods pass. LLVM 18.1.3 uses WK `035509` stages, matching L1 `286c34d8b` BTF/image and unchanged stock limits. Both arms use 68 descriptors; the frozen discovery plugin originally found only 62, a separate defect. Raw `results/p-port-immediate-20261010.tar.gz` retains failed setup and final logs, scoped compilation/load and family execution. No whole-image batch runs here. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md).

## Root cause

The patch identifies the same machine operation with two different port sources. Inference: the register-only lowering coupled the operation ABI to DX's source state. Decoder operand shape, register liveness and the transported port need separate treatment. [Retained patch](https://github.com/eunomia-bpf/ebpfos/commit/529b17822c767e1a4b496d7064ed6667549f89dd).

## Options and trade-offs

Keeping immediate forms unsupported is honest but loses coverage. Pretending DX supplied the port adds a false dependency; overwriting live RDX changes Linux state. Decoding the byte and reusing the operation adds modest C++/test effort while preserving registers, flags and accumulator effects. Separate native port helpers multiply interfaces and recreate retired imports; source rewrites and bytecode repair conflict with [Design P1–P4](../../docs/design.md). Stock admission still needs actual bindings and context. No latency was measured; four scoped admissions establish neither complete closures nor full-image gain. [Outcomes](../../experiments/p-asm-files/immediate-ports-20261010.csv).

## Decision and rule location

The handling lives in [asm_function_lifter.h](../../tools/componentizer/plan/asm_function_lifter.h), with [inline controls](../../tools/componentizer/plan/test_asm_inline_constraints.py) and [port driver](../archive/experiments/p-inline-asm/port_io_driver.c). [Design Compilation/KOperations](../../docs/design.md) owns instruction fidelity and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics and honest scope. Valid decoding alone grants no device/context authority.

## Notice it early

Compare register/immediate forms with unrelated full RDX live, partial accumulator writes and preexisting flags. Test byte boundaries and unavailable source AL; output-only registers are not initialized inputs. Separate missing descriptor discovery from lowering and actual stock rejection. [Retained controls/outcomes](../../experiments/p-asm-files/immediate-ports-20261010.csv).

## Related lessons

[Fixed-register coverage](fixed-register-operand-coverage.md), [operation discovery](mc-rule-without-image-binding.md), [narrow register facts](narrow-asm-input-upper-register-bits.md), [execution contexts](../../docs/dev/lessons/execution-context.md), [descriptor identity](descriptor-id-drift.md).
