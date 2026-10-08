# Whole-image type rules

| Rule | Functions newly admitted in WK | Representative differential test |
|---|---|---|
| Full x86 barriers to system SC fences; late BPF exchange uses one initialized four-byte word per function (374 barriers in 223 functions) | Pending full-run comparison | Original `rcu_segcblist_init` / `rcu_segcblist_add_len`: 2,048 paired KVM cases, zero return or forty-word state differences |
| Give global BPF exports default ELF visibility so libbpf retains independent argument checking | Pending WK full-run comparison | Original core `siginfo_layout`: **4,096** paired cases in separate four-vCPU KVM boots, **zero differences**, eleven layout results |
| Carry extra integer arguments in a caller-owned array after four register arguments; retain logical scalar types for linking | Pending WK full-run comparison | Generic seven-argument ABI control, mixed scalar widths: **4,096** paired cases in separate four-vCPU KVM boots, **zero differences**; named global independently accepted |
| Give unobserved void/primitive pointer parameters a stock zero-extent, read-only argument contract; replace unobserved direct-call operands with NULL | Pending WK full-run comparison | Original `__bpf_prog_ret1`: **4,096** paired cases in separate four-vCPU KVM boots, **zero differences**; named global independently accepted; constant result |
| Keep up to four pointer arguments in registers when lowering wide signatures; carry only integers in the caller-owned array | Pending WK full-run comparison | Previously verified nine-argument ABI control: **4,096** paired KVM cases, **zero differences**, 3,076 distinct results; named global independently accepted |

Hidden exports became static in libbpf; the compiler preserves their global
BPF argument contract. Native visibility and local helper linkage stay intact.
Admission counts and failure clusters come solely from WK's per-function
table and full-run comparison. Earlier lane load-loop measurements remain
archived as historical diagnostics; they are not WK admission counts.
**No whole-image increase is credited yet.**

Current WK objects (`20261008T002802Z`) retain default ELF visibility and
global BTF linkage for `siginfo_layout` and core `__printk_cpu_sync_put`.
The unused-pointer rule excludes comparisons, casts, captures, reads,
explicit source contracts and observed callee arguments; it grants no
memory extent or pointer trust. Existing BTF controls and whole-image LLVM
verification pass. Raw: `results/v-zero-extent-arguments-20261008.tar.gz`
(`unused-host/summary.json`, `unused-differential/comparison.json`,
`unused-differential/stock-verifier.log`, `visibility-in-current-wk.json`).

WK's first full table (`20261007T223250Z`) admits 391/20,965 functions
and records 1,811 global-linkage failures; the earlier visibility rule
awaits the next full comparison. WK notes that this baseline optimized
isolated mutable state as private.

WK's `20261007T223250Z` compiler rows report 709 stack-argument failures,
128 in the core. The core `__traceiter_mm_vmscan_lru_isolate` now emits BPF
with the argument rule; its admission is left to WK. The rule supports
integer tails and void/integer returns, checks the nullable ABI array, and
preserves source scalar types and width/extension mismatch refusals.
The register permutation lets `string_escape_mem` emit 302 instructions;
admission is left to WK. Five-pointer signatures remain unsupported.
Raw: `results/v-scalar-pointer-registers-20261008.tar.gz`
(`host/summary.json`, `core/comparison.json`, `differential/comparison.json`).

Raw: `results/v-whole-fences-20261007.tar.gz` and
`results/v-wk-type-diagnosis-20261007.tar.gz` (visibility comparison:
`visibility-comparison.json.gz`; differential: `scalar-differential/comparison.json.gz`).
Argument rule: `results/v-scalar-arg-packets-20261007.tar.gz`
(`core/comparison-typed.json.gz`, `host-typed/summary.json.gz`,
`differential-typed/comparison.json.gz`). No separate unit load loop is run.
Canonical stock admission image: `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF execution image: `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`
(the canonical image's syscall test execution previously returned `-524`).
The reusable C++ scalar driver copies the actual source body and constant
storage and supplies no callee implementations. Canonical IR/BTF/images
are referenced in place. Verifier rules and limits are unchanged.
