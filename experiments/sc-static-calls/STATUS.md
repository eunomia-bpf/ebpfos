# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings and source-field initializer/store effects | 0 credited; WK pending | Compiler controls pass; KVM pending |
| Constant callbacks, immutable ops objects and closed conditional inputs | 0 credited; WK pending | Compiler controls and canonical LLVM verification pass; KVM pending |
| Reject unresolved indirect calls before BPF code generation | 0 credited | Saved WK IR checks pass; no new execution |
| Recover initializer storage from matching source type graphs | 0 credited; WK pending | Type/storage controls and canonical LLVM verification pass; KVM pending |
| Retain nominal object types across compatible pointer merges | 0 credited; WK pending | Nominal identity/merge controls and canonical LLVM verification pass; KVM pending |
| Specialize constant callbacks that are also stored or observed; preserve their source pointer values | 0 credited; WK pending | Stored-pointer/address-observation controls and canonical LLVM verification pass; KVM pending |
| Substitute optional NULL callbacks and fold specialized guards before dependency analysis | 0 credited; WK pending | NULL-store and unreachable-call controls; canonical LLVM verification passes; KVM pending |

Latest rule removes **53 unresolved indirect sites**, including 46 across 23
variants of core `smp_call_function_many_cond` (92 to 46 sites). Each retains
two unresolved tracepoint calls. Four other variants lose their last unresolved
site; this is LLVM dependency analysis, not admission. Known callback/NULL
stores remain intact; dynamic optional callbacks stay open. All field target
sets and closed/encoded flags are unchanged. Canonical lowering: 350 specialized
calls / 248 variants, 36 indirect calls lowered, 3,506 unresolved sites including
copied bodies; 1,559 field entries. All 374 static bindings remain open.

Acceptance awaits the next full WK barrier table and closure-complete count.
The completed reference is **1,445 admitted / 1,377 closure-complete**, predating
these changes; saved-log attribution corrected its earlier 1,448 / 1,380.
The [ranked queue](PRIORITY.md) uses current CORE.md. No new closure fixture or
KVM execution.

Raw: `results/sc-null-callback-control-20261008.tar.gz`: `summary.json`,
`bindings.json`, `lower-result.json`, build/verification/control logs,
`null-store-control.log`, compiler plugins and compiler controls.
Previous: `results/sc-constant-callback-writes-20261008.tar.gz`: `summary.json`,
`bindings.json`, `lower-result.json`, build/verification/control logs (including
the initial failed instruction census), compiler plugins and compiler controls.
Earlier: `results/sc-source-storage-20261008.tar.gz` (194 recovered objects;
five field sets corrected), `results/sc-pointer-merges-20261008.tar.gz`
(53 call-site attribution changes, three core), `results/sc-immutable-ops-20261008.tar.gz`,
`results/sc-callx-20261008.tar.gz`. Canonical IR/BTF/images are referenced.
