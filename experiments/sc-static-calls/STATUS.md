# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exact optimized debug address declarations retain complete native local storage | 0 credited; next full WK pending | Not executed |
| Earlier native storage, SSA, varargs and register-effect rules | 0 credited; WK attribution pending | Not executed |

Canonical unassigned writes: **22,238 → 19,406**. **2,832 resolved in
1462 writers**, including **261 CORE sites in 136 writers** (printk, timers,
allocation and tracepoints). **116 existing uncertain records are refined**,
including three CORE sites; no new write sites. Callback binding entries retain `sysctl_head_finish`
as an additional writer. All **1,608 field sets / 374 static bindings remain
open**; **3,514 call sites remain unresolved**, with unchanged dispatches,
known targets and prototypes. APIC read (**8,860 compiled closures blocked**)
and clock read (**8,855**) remain first in [the ranking](PRIORITY.md).

Both compiler suites, canonical LLVM verification and the merged product build
pass. The new control fails against the previous analysis; fragments, adjusted
addresses, width/type conflicts, code bytes and allocation overruns remain
unresolved. WK 121314 reports **2,717 own-body admitted / 2,520 closure-complete**,
with 31 losses assigned to U/V, none to SC. WK 151459 compiler losses include
no formerly admitted bodies; stock admission is pending. No gain is attributed.

Raw: `results/sc-optimized-local-storage-20261009.tar.gz`: `summary.json`,
`checks.json`, `decision.json`, `effects-delta.json`, `regression-review.json`,
before/guarded reports, compiler snapshots, controls and `source.diff`.
`input-provenance.json` records the same pre-existing P ELF for both sides
and its difference from canonical native `vmlinux`. Canonical inputs stay in
place; raw outputs are compressed.

Distinct site counts: `results/sc-optimized-local-storage-site-counts-20261009.tar.gz`
(`summary.json`, `checks.json`, `site-delta.json`). These correct the earlier
record comparison, which counted refined records as removed and added sites.
