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
| Keep exact constant inputs for private callbacks with stores/observations; substitute closed nonnullable singleton flows | 0 credited; WK pending | Loaded singleton, private-store, address-observation and nullable-input controls pass; canonical LLVM verification passes; KVM pending |

Latest rule adds **8 specialized calls / 8 variants**, including two core
`smp_call_function_many_cond` variants. Each retains its two unresolved
`smp_ops` IPI methods. Field target sets and closed/encoded flags are unchanged.
Canonical lowering: 358 specialized calls / 256 variants, 36 indirect calls
lowered, 3,510 unresolved sites including copied bodies (four additional sites
from the new core variants); 1,559 field entries. All 374 static bindings remain
open. The prior guard rule removed 53 unresolved sites, 46 in core variants;
its report incorrectly called the remaining IPI methods tracepoint calls.

Acceptance awaits the next full WK barrier table and closure-complete count.
The completed reference is **1,444 admitted / 1,394 closure-complete** (WK
030431), predating these changes: its lowering log still has 214 specialized
calls / 155 variants. Its admission delta includes a BTF-name measurement repair.
WK 042115 has started with the updated compiler.
The [ranked queue](PRIORITY.md) uses current CORE.md. No new closure fixture or
KVM execution.

Raw: `results/sc-singleton-callback-flow-20261008.tar.gz`: `summary.json`,
`bindings.json`, `lower-result.json`, build/verification/control logs, compiler
plugins and controls (including the initial obsolete public-entry assertion);
`singleton-only-*` records the first trial with no canonical lowering change.
Previous: `results/sc-null-callback-control-20261008.tar.gz`: `summary.json`,
`bindings.json`, `lower-result.json`, build/verification/control logs,
`null-store-control.log`, compiler plugins and compiler controls.
Previous: `results/sc-constant-callback-writes-20261008.tar.gz`: `summary.json`,
`bindings.json`, `lower-result.json`, build/verification/control logs (including
the initial failed instruction census), compiler plugins and compiler controls.
Earlier: `results/sc-source-storage-20261008.tar.gz` (194 recovered objects;
five field sets corrected), `results/sc-pointer-merges-20261008.tar.gz`
(53 call-site attribution changes, three core), `results/sc-immutable-ops-20261008.tar.gz`,
`results/sc-callx-20261008.tar.gz`. Canonical IR/BTF/images are referenced.
