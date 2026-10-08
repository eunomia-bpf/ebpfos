# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source initializer, store, registration, copy, clear, assembly, register and stack effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Preserve seeded BTF records through pointer strides; retain erased pointer fields carrying code addresses as code effects | 0 credited; next WK full run pending | Complete canonical LLVM pipeline and both compiler suites pass; KVM pending |

The rule preserves the actual nominal record across a loop backedge with a
matching record layout; changed and byte strides remain unresolved. It also
retains code effects for **26 erased pointer fields**, including tracepoint
probe storage, without inventing prototypes. Unclassified writes increase
**35,016 → 40,119**: those effects were previously classified as data.
Static discovery adds a missing stub candidate to **310 tracepoint bindings**.
No additional set closes: **36 indirect calls lowered / 3,514 unresolved**.

The [ranked queue](PRIORITY.md) uses WK 093152 and current CORE membership:
clocksource reads **1,483 core / 14,387 image roots**, then core ops tables and
callbacks. APIC read blocks **8,801 compiled functions**. Counts overlap;
unknown writers and update destinations remain open.

WK reference: **2,009 admitted / 1,845 closure-complete**; this change has no
credited admission gain. Raw: `results/sc-record-strides-20261008.tar.gz`:
`summary.json`, before/final binding reports, `static-target-deltas.json`,
compiler controls, `source.diff`, frozen sources, verification logs and
`priority/`. Earlier control/LLVM failures and a clang frontend crash are
retained. Baseline is cached `87f5e69a` with identical shared compiler headers;
canonical IR/BTF/image files are referenced without copies.
