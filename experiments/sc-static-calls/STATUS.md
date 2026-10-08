# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source initializer, store, registration, copy, clear, assembly, register and stack effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Prefer native source views at dominated accesses over merged LLVM record names | 0 credited; next WK full run pending | Complete canonical LLVM pipeline and both compiler suites pass; KVM pending |

Discovery recovers **four scheduling callbacks / one RCU callback** from their
actual source fields. All earlier function target memberships remain present.
Source views on separate branches stay separate; conflicting applicable views
remain unresolved. Memory-effect proofs use the same native view and preserve
code-slot refusals. Unclassified writes increase **40,119 → 40,673** as incorrect
data-only classifications are removed. No additional set closes:
**36 indirect calls lowered / 3,514 unresolved**; static binding rows unchanged.

The [ranked queue](PRIORITY.md) uses current CORE/WK 093152 and the final C++
call report. Clocksource reads remain first; core ops tables and callbacks
follow. APIC read blocks **8,801 compiled functions**. Counts overlap;
unknown writers and update destinations remain open.

WK reference: **2,009 admitted / 1,845 closure-complete**; no gain is attributed
to this change. Raw: `results/sc-call-storage-20261008.tar.gz`: `summary.json`,
`target-deltas.json`, before/final binding reports, compiler controls,
`source.diff`, frozen sources and `priority/`. The intermediate loss of a
work-queue callback and a control missing its load location are retained;
the final comparison corrects both. Baseline is cached `edf40778` with identical
shared headers. Canonical IR/BTF/image files are referenced without copies.
