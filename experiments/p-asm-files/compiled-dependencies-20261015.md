# Restore available compiled callees

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Link actual referenced compiled providers even when other source dependencies fail; empty type-annotation tuples equal absent tuples | **1 / 1 / 0**, focused `internal_add_timer` comparison; WK batch pending | Both original bodies pass `llvm-diff`; 24 host pointee comparisons; KVM load only |

The baseline fails to resolve `calc_wheel_index` (-2). The repaired pair loads
and independently checks both originals: 122 load instructions, 135 processed,
unchanged 1,000,000 limit. No timer function executes, and no in-place switch,
closure-completeness gain or per-call cost is claimed. Existing source trap/event
obligations stay recorded.

The generic route uses actual undefined ELF symbols and the compiler's native-edge
distinction to select retained compiled providers. The ordinary typed LLVM linker
checks their physical ABI, source layouts, annotations and shared storage. Failed,
missing, native and merely source-event descendants are not inserted. Native
imports remain the caller's actual imports; no new native exemption is added.
Nonempty differing contracts still refuse. Seven annotation controls and 35
routing/cache controls pass. A saved first-stop join lists 356 candidates, not
356 advances; WK measures the complete class.

Raw: `results/p-compiled-dependencies-20261015/`. `actual-regression-final/`
contains the complete KVM comparison on the unchanged WK image, SHA256 in the
[input CSV](compiled-dependencies-20261015-inputs.csv). The first guest retains
both verdicts but its transport helper lacked the final status file; the repeated
final guest completes. Frozen selected units, source/tools and replay scripts are
in `replay-inputs.tar.gz`; canonical IR/BTF/images are borrowed in place.

[Counts](compiled-dependencies-20261015-counts.csv),
[loads](compiled-dependencies-20261015-loads.csv),
[binding](compiled-dependencies-20261015-bindings.csv),
[saved candidates](compiled-dependencies-20261015-candidates.csv).
