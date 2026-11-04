# The variadic state pointer exceeded the call-register limit

A variadic call can exceed BPF's five argument registers after its source arguments have already been lowered. Four real data pointers leave one register for the list state, so independently adding a scalar packet loses an otherwise compilable call.

## What happened

On 2026-10-10 [6cd1e811](https://github.com/eunomia-bpf/ebpfos/commit/6cd1e8114bf1445984f7ce5587becfd514930ed4) repaired the three `110731` compilation losses `chr_dev_init`, `unix98_pty_init` and `vcs_init`. Their `device_create` calls gained a sixth fixed argument: four source data pointers, an integer and the added variadic list pointer. They previously compiled, but unavailable dependencies prevented their stock measurement. [Checkpoint and CSV](../history/wk-runs/wk-20261010T110731Z-compiler-checkpoint.md), [repair analysis and CSV](../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md).

The compiler now appends fixed integer words after the existing 24-byte native
list prefix when there are four fixed pointers. All pointers stay in
registers; original GP offsets and overflow positions still count the source
fixed arguments. The same call-local lifetime covers the enlarged record.
Source types remain separately retained, physical debug parameters are
remapped, and the existing linker ABI marker records field indices, widths
and extension attributes. No pointer-read or write contract changes.

[Scoped before/after checks](../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md)
restore all three compilations. The actual
`device_create` body still fails at its separate seven-argument
`device_create_groups_vargs` call. Eight host scalar-width profiles give
2,136 matching pairs; separate native/eBPF KVM boots give 4,096 matching pairs
and two independently verified scalar exports, with 289 instructions processed. LLVM 18.1.3/BPF v3 uses unchanged stock rules/budgets; native canonical Linux #10 and test Linux #108 boot separately. The final source rebuild reproduces the tested generic and four Linux lowered outputs byte for byte. Raw `results/v-varargs-fixed-20261010.tar.gz` retains scoped commands, initial attempts and final controls. No Linux body is admitted or executed here; containing WK admission remains pending.

## Root cause

Two valid argument transformations independently consumed the same remaining physical register. Logical source argument count alone did not describe the final ABI. The three real callers reproduce the code-generation regression; the generic before arm unexpectedly emits because an existing address-read rule reduces pointer pressure. Its successful codegen remains recorded rather than recast as a rejection. [Actual diagnostics](../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.csv).

## Options and trade-offs

Sharing the existing list costs one eight-byte field per fixed integer and extra scalar stores/loads but avoids a second packet pointer. Keeping all data pointers in registers preserves their pointer contracts; retaining the native prefix, original GP/overflow positions, exact widths/extensions and call-local lifetime preserves source varargs semantics. A separate packet is simpler in smaller pointer profiles and fails at this profile; packing pointer bits as integers would lose authority. Five real pointers remain unsupported by this repair. The generic C++ change and metadata remapping cost compiler effort, fit [Design P2/P3/P4/P9](../../docs/design.md), and change no verifier limit. No cycles, Linux performance, returned-pointer use or arbitrary variadic support is established by the bounded controls.

## Decision and rule location

The rule lives in [native_varargs.h](../../tools/componentizer/idioms/native_varargs.h); its width and separate-unit controls live in [test_varargs_fixed_scalars.py](../../tools/componentizer/idioms/test_varargs_fixed_scalars.py). The existing linker marker retains the shared storage layout; matching physical pointer counts do not erase source types. [Design Compilation](../../docs/design.md) owns faithful generic lowering, while [Implementation Headline](../../docs/implementation.md) keeps compilation separate from stock admission. Pointer-provenance rollout remains held and per-CPU is unchanged.

## Notice it early

Check the physical call after all argument transformations: the generic
before diagnostic unexpectedly emits because an existing address-read rule
reduces its register pointer count. Its successful codegen is retained in
`results/v-varargs-fixed-20261010.tar.gz` (`generic-before.ll` and logs), not
reported as a rejection. The real WK caller failures establish this regression.
Include a source call with four pointers plus fixed integers, repeated starts/copies, a body without va_start and separate units with different integer widths. Inspect physical debug parameter remapping as well as final code generation. An independently safe scalar fixture cannot supply pointer authority for the real Linux callers.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [scalar packet lifetimes](scalar-argument-packet-lifetimes.md), [typed import descriptions](typed-import-needs-logical-source-prototype.md), [regressions before new rules](current-baseline-before-candidate.md).
