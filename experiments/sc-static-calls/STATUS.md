# SC: whole-image target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Static bindings, registration effects and typed initializer/store sets | Pending corrected WK full run | Compiler controls pass; execution pending |
| Read-only arrays and private mutable callback storage | Pending corrected WK full run | Compiler controls pass; execution pending |
| Constant callbacks through defined wrappers; source BTF prototypes and C `_Bool` debug types | Pending corrected WK full run | Compiler controls and canonical LLVM verification pass; execution pending |
| Diagnose remaining register-indirect calls before BPF code generation, retaining source field/effect reasons | 0 credited; next WK pending | Saved WK IR checks and compiler controls pass; no new execution |

WK's first full run has **257 `callx` rejections**, including the coordinator's
170 functions labelled only indirect-call candidates. The final compiler
check diagnoses all 257 (337 remaining calls); all **391 previously admitted
final IR units pass**. This produces an explicit compiler failure for open
calls; it does not close their target sets or earn admission credit.

Canonical verification passes: 602 static calls / 374 bindings; 35 indirect
calls lowered, 3,462 unresolved or unsupported including copied helper bodies.
Callback specialization totals 206 calls / 147 variants / 57 source helpers,
including `flush_tlb_multi` → `on_each_cpu_cond_mask` →
`smp_call_function_many_cond` with `should_flush_tlb`. All 1,561 field target
sets and closed flags remain unchanged. No new closure fixture or KVM run.
WK's reference is 391 admitted / 294 closure-complete, with its documented
private-mutable-state limitation; acceptance awaits its corrected full run.

The [ranked queue](PRIORITY.md) uses WK's graph and 2,118 image core members.
The callx subset starts with `clocksource.read` (1,180 core / 13,725 image
roots), firmware-node operations and scheduler methods; unresolved write
effects prevent closure. `bpf_prog.bpf_func` remains first across all call
barriers (1,410 / 13,912), with dynamic stored values.

Raw: `results/sc-callx-20261008.tar.gz`: `summary.json`, `bindings.json`,
`callx-failures.json`, `callx-sites.json`, `ranked-callx-bindings.json`,
`batch-check/summary.json`, `batch-check/checked.json`, `batch-check/diagnostics/`,
`batch-check.log`, `lower-result.json`, `verified-lower.log`, `build.log`,
`subprograms-build.log`, `pass.so`, `subprograms.so`, `census.so`, `controls.log`,
`static-controls.log`, `controls/fixture*`, `controls/indexed_fixture*`,
`controls/open_fixture*`, `controls/open-final-diagnostic.log`.
Recheck: `check-callx.py --wk-run results/wk-20261007T223250Z --plugin
SUBPROGRAMS.so --out OUTPUT`. Canonical inputs are referenced, not copied.
Earlier callback evidence: `results/sc-forwarded-callbacks-20261008.tar.gz`
(`summary.json`, `bindings.json`, compiler/control logs, binaries and controls).
