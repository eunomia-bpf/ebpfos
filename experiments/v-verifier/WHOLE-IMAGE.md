# Whole-image type rules

| Rule | Functions newly admitted in WK | Representative differential test |
|---|---|---|
| Full x86 barriers to system SC fences; late BPF exchange uses initialized stack storage | Not isolated in the mixed WK delta | Original `rcu_segcblist_init` / `rcu_segcblist_add_len`: 2,048 paired KVM cases, zero return or state differences |
| Default ELF visibility for global BPF exports preserves independent prototype checking | WK mixed-rule total 1,056 independently admitted bodies; global-linkage failures now 26. `siginfo_layout` and `__printk_cpu_sync_put` admitted | Original core `siginfo_layout`: 4,096 paired cases, zero differences, eleven results |
| Carry extra integer arguments in a caller-owned array; retain logical scalar types for linking | Not isolated in the mixed WK delta | Generic seven-argument ABI control: 4,096 paired cases, zero differences; independently accepted global |
| Stock zero-extent read-only contract for unobserved void/primitive pointer arguments; NULL for unobserved direct-call operands | Pending next WK full comparison | Original `__bpf_prog_ret1`: 4,096 paired cases, zero differences; independently accepted global |
| Keep up to four pointer arguments in registers for wide signatures; carry only integers in the array | Pending next WK full comparison | Generic nine-argument ABI control: 4,096 paired cases, zero differences, 3,076 results; independently accepted global |
| Select small immutable data-table contents directly; preserve actual pointer roots, modular GEP indices and dominating source index tests | Pending next WK full comparison; LLVM verification across the image passed (348 functions transformed, not an admission count) | Original `intel_pmu_event_map`: 4,096 paired cases, zero differences, nine results. Generic pointer-table control: 4,096 paired cases, zero differences, three results. Both independently accepted globals |
| Complete empty forward enum descriptions from one unannotated matching-image definition, including enum64 | Pending next WK full comparison; whole-image LLVM verification passed (four descriptions completed, not an admission count) | Generic nested-enum control: 4,096 paired KVM cases, zero differences, 1,236 results; independently accepted global |
| Project private prototypes after LLVM argument promotion/deletion before lowering wide signatures; retain fixed allocas in the new entry block | Pending next WK full comparison; whole-image LLVM verification passed (15 prototypes projected, not an admission count) | Generic promoted/deleted-argument control: 4,096 paired KVM cases, zero differences, 3,460 results; independently accepted global |

WK's `20261008T002802Z` full table records 1,056/20,965 independently
admitted bodies and 989 closure-complete functions. The original full-load
comparison was +598; later saved-log attribution recovered 67 more body
successes without a compiler rerun. Several compiler rules and a shared-state
batch repair are included; no isolated per-rule delta is available. Whole-image admission measurements
come only from WK, with stock verifier semantics and limits unchanged.

New table rule raw: `results/v-constant-table-loads-20261008.tar.gz`
(`whole-image.log`, `host/summary.json`, `differential/comparison.json`,
`pointer-differential/comparison.json`, both `stock-verifier.log` files,
`wk-observation.json`). Host controls cover modular wraparound, source
index-based NULL tests, and exclusions for mutable, weak, externally
initialized, volatile, atomic, mismatched, poisoned and function tables.
The native source and BPF source execute in separate four-vCPU KVM boots.
Canonical IR/BTF/images are referenced in place.

Enum rule raw: `results/v-forward-enums-20261008.tar.gz`
(`host/summary.json`, `whole-image.log`, `enum-differential/comparison.json`,
`enum-differential/stock-verifier.log`, `before-kvm.log`, `kvm.log`).
The recorded `x86_del_exclusive` object previously lost BTF because its
nested `intel_cpu_type` callback return emitted a zero-sized enum. Stock
BTF now accepts the description; independent verification still rejects
its unbounded array access. The enum differential is a compiler control,
not Linux-source coverage.

Private argument rule raw: `results/v-lto-argument-types-20261008.tar.gz`
(`whole-image-final.log`, `host-verified/`, `existing-final/`, `differential2/`,
`program.o`, `final-object.sha256`, `wk-observation.json`, `rule-checks.json`,
`abi-*-codegen.log`, `abi-verified.log`, `control-baseline*.log`,
`entry-alloca-before.log`). Original `__perf_tp_event_target_task` and
`ZSTD_decompressSequencesLong_bmi2` now receive the physical ABI; direct
codegen of the raw perf extraction still fails on an unsupported instruction.
The differential is a compiler control, not Linux-source coverage.

Earlier raw: `results/v-whole-fences-20261007.tar.gz`,
`results/v-wk-type-diagnosis-20261007.tar.gz`,
`results/v-scalar-arg-packets-20261007.tar.gz`,
`results/v-zero-extent-arguments-20261008.tar.gz`,
`results/v-scalar-pointer-registers-20261008.tar.gz`.
Stock canonical admission image SHA256:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF execution image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`
(the canonical image's syscall test execution previously returned `-524`).
