# SC: whole-image target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Static bindings, registration effects and typed initializer/store sets | Pending corrected WK full run | Compiler controls pass; execution pending |
| Read-only callback arrays and private mutable callback storage | Pending corrected WK full run | Compiler controls pass; execution pending |
| Constant callbacks: specialize actual helper bodies using source BTF prototypes | Pending corrected WK full run | Compiler controls and canonical LLVM verification pass; execution pending |
| Follow callbacks through defined wrappers; retain C `_Bool` debug types for LLVM `i1` | Pending corrected WK full run | Forwarding, escape and prototype controls pass; execution pending |

The latest rule adds **82 resolved calls / 68 helper variants**: totals are
206 calls, 147 variants and 57 source helpers. This includes
`flush_tlb_multi` → `on_each_cpu_cond_mask` → `smp_call_function_many_cond`,
with `should_flush_tlb` as the actual callback. Open source entries remain
open; address observation, storage escape and unavailable forwarding bodies
prevent specialization. All **1,561 field target sets and closed flags are
unchanged**.

Canonical LLVM verification passes: 602 static calls / 374 bindings;
35 indirect calls lowered and 3,462 unresolved or unsupported, including
copied helper bodies. These are compiler counts, not admission gains.
WK's reference is 391 admitted / 294 closure-complete, with its documented
private-mutable-state limitation; acceptance awaits the corrected full run.
The [ranked queue](PRIORITY.md) now uses WK's graph and the current 2,118
image core members. Largest: `bpf_prog.bpf_func` (1,410 core / 13,912 image
roots), then `clocksource.read` (1,180 / 13,725); unresolved stored-value
effects keep both sets open. No new closure fixture or KVM execution.

Raw: `results/sc-forwarded-callbacks-20261008.tar.gz`: `summary.json`,
`bindings.json`, `lower-result.json`, `verified-lower.log`, `controls.log`,
`static-controls.log`, `build.log`, `pass.so`, `census.so`,
`controls/argument_taken_fixture*`, `controls/argument_taken-specialized.json`,
`controls/argument_escape_fixture*`, `parameter-debug`, `parameter-debug.json`,
`parameter-debug-reference-diagnostic.txt`. Earlier evidence:
`results/sc-core-callback-specialization-20261008.tar.gz` and
`results/sc-private-callback-storage-20261007.tar.gz` (their `summary.json`,
`bindings.json`, compiler/control logs, binaries and cited controls).
