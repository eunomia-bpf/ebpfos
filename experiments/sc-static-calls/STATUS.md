# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings and dispatch; initializer/store/registration/copy effects; native object, clear, assembly and register memory summaries | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Recover stack storage types from complete debug declarations whose native BTF layout matches the allocation | 0 credited; next WK full run pending | Both compiler suites and complete canonical LLVM pipeline pass; KVM pending |

Latest rule recovers **2,986 stack objects**, including **445 in 374 core
functions**. It classifies another **1,054 stores / 616 reads / 548 memory
intrinsics** as data effects (core: **96 / 51 / 49**). Callback slots retain
ordinary target and prototype analysis; conflicting complete declarations
stay unresolved. Unsupported declarations preserve existing named-record
information. The comparison caught and repaired a regression losing that
information; valid targets remain, while 16 fields' target assignments change,
including removal of callbacks attributed to unrelated, identical LLVM layouts.

**36 indirect calls lowered / 3,514 unresolved**, unchanged. No additional
binding set closes; unclassified writes fall **36,854 → 35,176**.
WK reference: **2,009 admitted / 1,845 closure-complete** (canonical 093152).
This rule is not credited with that run's gains.

The [ranked queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**) and core callbacks. WK 093152 reports APIC read blocking
**8,801 compiled functions**. Counts overlap and measure priority, not admission;
unknown writers and update destinations remain open.

Raw: `results/sc-stack-storage-20261008.tar.gz`: `summary.json`,
`stack-source-objects.json`, `classified-effects.json`, `changed-fields.json`,
`compare.py`, before/after binding reports, compiler controls and verification
logs, frozen compiler sources and `source.diff`. Initial reports retain the
repaired target-loss regression. Canonical IR/BTF/image paths are referenced;
assembly plugins are frozen WK 055751 snapshots. Earlier evidence remains in
committed report history and `results/sc-register-state-20261008.tar.gz`.
