# Memory-helper inlining: candidate withheld

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Remove the `norecurse` prerequisite for small bound memory-helper inlining | 0 credited; both scoped Linux callers remain uncompiled; compiler unchanged | Existing generic control: 8,192 separate native/eBPF KVM pairs, zero differences |

WK `020934` lists 83 argument-ABI failures. `update_iter` retains its
`ftrace_mod_get_kallsym` argument error: CPU assembly excludes that helper.
`__vfs_setxattr_noperm` inlines the real `__vfs_setxattr` body but then stops
at the unresolved `xattr_handler.set` target, prototype and write effects.
The candidate is withheld; no whole-image run or Linux admission is claimed.

The generic control removes only LLVM's `norecurse` fact before preparation,
retains aliased volatile updates, and matches all six output words. Three
ordinary exports independently verify on stock Linux #108 (158 processed
instructions). Earlier O0 controls stop at the observation export's nullable
memory writer; they execute no BPF cases. Pass-nesting and Python import
failures, and restoration of recorded source binding after scoped extraction,
remain in the raw evidence. No pointer/write contract or per-CPU rule changes.

[Key data](MEMORY-INLINE-SCREEN-20261011.csv) and
[paired observations](MEMORY-INLINE-SCREEN-20261011.cases.csv) cite
`results/v-memory-inline-attribute-20261011/`, compressed as its adjacent
`.tar.gz`: frozen compiler/candidate, selected source and lowering, executed
artifacts and guest logs. Canonical IR/BTF/images remain references.
