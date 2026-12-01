# Pointer annotation placement changed the emitted BTF

A source declaration mentioning a pointer tag does not establish that the
object file contains it. In this Clang control, putting the annotation after
the field declarator silently omitted the BTF tag.

The [reference prototype's host controls](../../experiments/proto/archive/runtime/entry-object-reference/tags.csv)
compile the same declaration as C and C++ with Clang 18.1.3 for BPF. Placing
`btf_type_tag("kptr")` before `*` emits one `TYPE_TAG 'kptr'` in both languages.
Placing it after the field declarator emits zero in both. The C++ before-pointer
form warns that the attribute is ignored while still emitting the tag in BTF.
Thus the warning alone neither establishes nor disproves the BTF contract.
Raw commands, source, diagnostics, objects and BTF dumps are in
`results/proto-entry-object-reference-20261011-08/`; these four rows are host
metadata observations, not executions.

Earlier run `-03` emitted an untagged slot whose load was scalar. Its image's
unrelated tracing-hook filter stopped the subsequent acquire first; it did
not measure pointer-acquisition safety. The later tagged C fixture through
the stock TC hook reaches ownership checking and eventually executes, with
its other failures retained in the [analysis](../../experiments/proto/archive/runtime/entry-object-reference/analysis.md).
An initial host check assumed C++ could not emit the tag; the observed one-tag
result disproved that assumption and prompted the four controls.

The [numeric-record controls/CSV](../experiments/p-asm-files/numeric-record-reads-20261020/analysis.md) repeat this with an RCU record field: the after-asterisk spelling emits no tag in either LLVM debug metadata or BTF, while the before-asterisk spelling retains it in both. The corrected tagged-slot regression uses the actual emitted qualifier and remains excluded from numeric reads. Source, compiler commands, IR and objects stay in `results/p-numeric-record-reads-20261020/tag-placement/`.

Inspect emitted BTF at a pointer interface rather than inferring it from
spelling or warnings. This is one compiler-version/declaration control, not a
generic lowering, a reason to suppress warnings, or a product generator.
[Design Compilation](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own the
compiler and evidence rules.
