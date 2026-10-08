# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings and source-field initializer/store effects | Pending WK | Compiler controls pass; execution pending |
| Constant callbacks, immutable ops objects and closed conditional inputs | 0 credited; next WK pending | Compiler controls and canonical LLVM verification pass; execution pending |
| Reject unresolved indirect calls before BPF code generation | 0 credited | Saved WK IR checks pass; no new execution |
| Recover initializer records without a native BTF VAR using full source debug/BTF and LLVM storage matching | 0 credited; next WK pending | Type, storage and call controls pass; canonical LLVM verification passes; execution pending |
| Retain nominal object types across compatible pointer merges | 0 credited; next WK pending | Same-layout different-record, loop-seed and erased-input controls pass; canonical LLVM verification passes; execution pending |

Source storage recovery finds **194 objects** and corrects five callback
field sets. Pointer merges change 53 recorded call sites, including three
core sites: the `fwnode_operations.put` field/target is recovered, and a trace
callback writer is retained. These are source-attribution changes, not closed
calls or admissions. Existing field closed/encoded flags remain unchanged.
Canonical lowering remains 214 specialized calls / 155 variants, 36 indirect
calls lowered and 3,467 unresolved sites including copied bodies; the field
table has 1,559 entries. All 374 static bindings remain open.

Acceptance awaits WK's next full barrier table and closure-complete count;
its completed reference is 1,448 admitted / 1,380 closure-complete (the completed batch predates these changes). No new KVM
run or closure fixture. The [ranked queue](PRIORITY.md) follows current CORE.md.

Raw: `results/sc-source-storage-20261008.tar.gz`: `summary.json`,
`bindings.json`, `static-bindings.json`, `lower-result.json`, compiler/control
logs, compiler plugins, `controls/`, `static-controls/`. Canonical IR/BTF/images
are referenced, not copied. Previous checks: `results/sc-immutable-ops-20261008.tar.gz`
and `results/sc-callx-20261008.tar.gz`.

Pointer-merge raw: `results/sc-pointer-merges-20261008.tar.gz`: `summary.json`,
`current-bindings.json`, `previous-bindings.json`, both result/verification
logs, static binding data, compiler plugins and compiler controls. The
source-storage archive was refreshed using `EBPFOS_FIELD_BINDINGS_OUT`;
its earlier eight target-set changes were stale: the final rule changes five.
An initial control build omitted the verifier header; the corrected run passed.
