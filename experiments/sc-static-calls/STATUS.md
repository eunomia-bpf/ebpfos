# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain producers from complete duplicate native record graphs | 0 credited; full WK acceptance pending | Not executed |

The C++ rule recovers **116 missing tracepoint keys** (194 → 310),
**1,018 target entries across 234 field sets**, and their writers. Static
update summaries gain 59,508 candidate entries; unresolved key/value
correlations still produce broad dependencies. It preserves
nominal field IDs, native field prototypes and every previous target/writer;
all **1,608 field sets / 374 static bindings remain open**. Lowering still
reports **3,514 unresolved calls**. The matched whole-image comparison retains
65 additional uncertain call effects and resolves five; no explicit uncertain
store, intrinsic or assembly site disappears. Both compiler suites, the new
control and canonical LLVM verification pass; the previous analysis fails
the new control. The merged product build and indirect-call suite pass.

WK 151459: **2,734 own-body admitted / 2,537 closure-complete**; +17 each,
without per-rule attribution. Its two admission losses are V, none SC. APIC
read (**8,920 compiled closures blocked**) and clock read (**8,915**) remain
first in [the ranking](PRIORITY.md). Their target sets are still open; unknown
writes and key updates remain unresolved. The earlier storage candidates stay
deferred. Native/eBPF differential execution has not run for this rule.

Raw: `results/sc-hub-binding-effects-20261009.tar.gz`: `summary.json`,
`field-producer-delta.json`, `comparison-diagnostics.json`, before/after
reports, frozen compiler sources/controls and matched plugin builds. Initial
mixed-plugin failures and a corrected diagnostic offset/index error are
retained. The existing archived canonical ELF is streamed in memory; canonical
IR/BTF/images stay in place. WK 181325 predates this change; the watcher must
run the new compiler before acceptance.
