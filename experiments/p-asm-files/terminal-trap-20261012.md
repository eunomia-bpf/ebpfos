# MSR readback and terminal UD2, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing RDMSR/WRMSR recovery | No new admission measurement. WK now compiles 91/97 former RDMSR and 60/62 former WRMSR failures; no MSR refusal remains. | Published [RDMSR](rdmsr-unchecked-20261011.md) and [WRMSR](wrmsr-unchecked-20261012.md) families: 1,024 pairs each; reused. |
| Exact terminal UD2; original `unreachable`/file `noreturn`, no source trap tables; existing KF_NORETURN marker | Original admission pending WK. `BUG_func` reaches codegen; `repair_env_string` passes TRAP lowering then stops at `memmove`. | One family: 16 separate-native/L1 KVM pairs, zero differences; eight normal returns and eight real #UD/SIGSEGV deaths. |

LLVM 18.1.3; native Linux 7.1.8 #14 and L1 #16, matching configurations.
Family admission: eight processed instructions, 43 JIT bytes. Final producer
reproduces the executed ELF. Six trap and nine dependency host test methods
pass. The first CALL-ended proof failed before instruction processing; the
existing scalar terminal marker fixes it without verifier changes.

Native exception handling and the test-only ioctl entry serve this diagnostic.
Both `asm_exc_invalid_op` and `exc_invalid_op` remain explicit closure
dependencies; compiled hardware entry/return is open. Returning/table-bound
traps remain refused. Normal test-run still returns EPERM.

Fixture-free #17, kernel `3efbed392`, is published at
`.build/p-trap-context/fixture-free-image`; SHA256 `5595d6a577075294`.
Its matching-BTF family load passes, with zero executions. WK alone measures
original gains. Current APIC targets use MMIO; dispatch and buffer contracts
remain SC/V work.

Raw `results/p-terminal-trap-20261012/`, retained as
`results/p-terminal-trap-20261012.tar.gz`; adjacent
[key CSV](terminal-trap-20261012.csv) includes failed attempts and WK readback.
