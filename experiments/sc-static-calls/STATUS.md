# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings and source-field initializer/store effects | 0 credited; WK pending | Compiler controls pass; KVM pending |
| Constant/private callbacks, immutable ops objects, NULL guard folding and preserved pointer observations | 0 credited; WK pending | Compiler controls and canonical LLVM verification pass; KVM pending |
| Reject unresolved indirect calls before BPF code generation | 0 credited | Saved WK IR checks pass; no new execution |
| Match source storage and retain record types across pointer merges | 0 credited; WK pending | Type/storage controls and canonical LLVM verification pass; KVM pending |
| Recover embedded-list callback fields from seeded pointer-load loops and matching source/BTF record views | 0 credited; next WK full run pending | Changed-type, unknown-input and conflicting-view controls pass; KVM pending |
| Follow static-call destination stores; retain unknown branches and replaceable initializers; close nonescaping private key slots | 0 credited; next WK full run pending | Four before/after compiler controls pass; KVM pending |

Latest rule recovers/corrects fields at **100 unresolved sites**, including
**seven sites in six core functions**. Scheduling's `balance_callback.func`
now has one observed target instead of ten unrelated candidates;
`__wake_up_common` resolves to `wait_queue_entry.func` and its 11 stored targets.
Source views identify fields; they grant no pointer authority. Open writers,
registration inputs and prototype mismatches remain unresolved.

Canonical LLVM verification passes: **36 indirect calls lowered / 3,510
unresolved sites**, unchanged; **1,570 field entries** (11 added), 358 specialized
calls / 256 variants. No field set or static binding became closed. The attempted
immutable-load rule produced no whole-image gain and was removed.

Acceptance awaits WK's next full barrier table and closure count. Completed
reference: **1,444 admitted / 1,394 closure-complete** (WK 030431); its delta
includes a BTF-name measurement repair. WK 042115 uses the prior callback rules
and is in load preparation; it predates this source-view rule. No new closure
fixture or KVM execution. [Ranked queue](PRIORITY.md).

Destination analysis now records six additional unresolved tracepoint updates
(each has 310 observed keys). Previously, known keys suppressed destination
uncertainty. Static entries/targets and the indirect report remain unchanged;
all 374 static entries stay open. APIC is still the largest ranked call barrier.
Raw: `results/sc-key-destinations-20261008.tar.gz`: `summary.json`, `compare.py`,
binding reports/baselines, before/after controls, plugins and build/verification
logs. No admission or execution gain is claimed.

Raw: `results/sc-core-call-flows-20261008.tar.gz`: `summary.json`,
`changed-calls.json`, `changed-fields.json`, `source-view-bindings.json`,
`source-view-static-bindings.json`, build/verification/compiler-control logs and
plugins; initial failed controls/analysis logs and the removed immutable-load
trial are retained. Canonical IR/BTF/images are referenced, never copied.
