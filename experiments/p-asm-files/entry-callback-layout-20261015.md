# Callback layouts at the native entry boundary

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Compare callback return type, arity and every parameter recursively during cold preparation | 23 / 0 / 0; prepared87→110 of111 | Paired KVM preparation, same linked object;12 actual-comparator host controls |


RT image: `.build/p-entry-callbacks-20261015/image-controlled/`.
SHA256 `b9ba9ecd07741973925fb246e171e46b6e3fcb3e6a83a666d002679be8caa31c`. Kernel `e96d53bd85913f540a76d132d39646061aa1befd`.
All110 candidates also prepare together and close unpublished at state0.
**Activated/executed here:0.** RT owns the existing switch/journal.
`get_avenrun` keeps its scalar/array mismatch; per-call cycles are unmeasured.
This adds only cold preparation checks: no wrapper or invocation instruction.

Paired KVM: Linux7.1.8#6 / Clang18.1.3,4 CPUs/2GiB, actual TSC; same linked
ELF, authority table and manager. All native BTF type bytes are equal; only
two init-symbol characters change. All other L1 unit function bodies compare
equal (the generated init symbol is renamed). No whole/module batch.

An initial live-relinker image includes an unrelated VAR-alias transform and
rejects before preparation; frozen RT tooling gives the paired result. IDs
were unchanged. The retired pahole1.31 tool was rebuilt; failures are retained.

[Counts](entry-callback-layout-20261015-counts.csv),
[all candidates](entry-callback-layout-20261015-verdicts.csv),
[controls](entry-callback-layout-20261015-controls.csv),
[inputs](entry-callback-layout-20261015-inputs.csv). Raw journals, verifier
logs and replay: `results/p-entry-callbacks-20261015/`.
