# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings and source-field initializer/store effects | Pending WK | Compiler controls pass; execution pending |
| Constant callbacks, immutable ops objects and closed conditional inputs | 0 credited; next WK pending | Compiler controls and canonical LLVM verification pass; execution pending |
| Reject unresolved indirect calls before BPF code generation | 0 credited | Saved WK IR checks pass; no new execution |
| Recover initializer records without a native BTF VAR using full source debug/BTF and LLVM storage matching | 0 credited; next WK pending | Type, storage and call controls pass; canonical LLVM verification passes; execution pending |

The latest rule recovers **194 objects** and corrects **eight callback field
sets**, including separating `device_attribute` from physically merged
`freq_attr`/`kobj_attribute` storage. No field closed/encoded flags change.
Canonical lowering remains 214 specialized calls / 155 variants, 36 indirect
calls lowered and 3,467 unresolved sites including copied bodies. All 374
static bindings remain open; two updates have unresolved key destinations.

Acceptance awaits WK's next full barrier table and closure-complete count;
its completed reference is 1,056 admitted / 989 closure-complete. No new KVM
run or closure fixture. The [ranked queue](PRIORITY.md) follows current CORE.md.

Raw: `results/sc-source-storage-20261008.tar.gz`: `summary.json`,
`bindings.json`, `static-bindings.json`, `lower-result.json`, compiler/control
logs, compiler plugins, `controls/`, `static-controls/`. Canonical IR/BTF/images
are referenced, not copied. Previous checks: `results/sc-immutable-ops-20261008.tar.gz`
and `results/sc-callx-20261008.tar.gz`.
