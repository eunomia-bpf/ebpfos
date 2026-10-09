# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exact optimized local storage declarations (product) | 0 credited; next full WK pending | Not executed |
| Retained pointer storage candidate | 0; deferred: leading hubs unchanged, two coverage checks fail | Not executed |

Product unassigned writes remain **19,406**. The optimized-local rule resolved
**2,832 sites**, including **261 CORE sites in 136 writers**; 116 existing
records were refined. All **1,608 field sets / 374 static bindings remain open**;
**3,514 call sites remain unresolved**. APIC read (**8,860 compiled closures
blocked**) and clock read (**8,855**) remain first in [the ranking](PRIORITY.md).

The candidate resolves **69 sites / five CORE sites**, retains ten additional
uncertain sites outside CORE and changes no calls or targets. Both compiler
suites and canonical LLVM verification pass; the new control fails against the
previous analysis. It loses three scoped effects and writers on three field
entries, so it stays out of the product. The 49 checked allocation/scheduler
sites match the existing report: child-node extents and missing containing
objects on incoming paths prevent the span proof. No unsafe fallback was added.

WK 121314: **2,717 own-body admitted / 2,520 closure-complete**; admission losses
are U/V, none SC. WK 151459 stock admission remains pending; no gains credited.

Raw: `results/sc-source-pointer-storage-20261009.tar.gz`: `summary.json`,
`decision.json`, `checks-failed-coverage.json`, `coverage-failures.json`,
before/guarded reports, compiler snapshots/controls, `candidate.diff`,
`inspected-writes.jsonl`, `inspection-identity-check.json` and regression review.
Product rule evidence: `results/sc-optimized-local-storage-20261009.tar.gz` and
`results/sc-optimized-local-storage-site-counts-20261009.tar.gz`. The same
pre-existing P ELF is used on both sides and differs from canonical native
`vmlinux` (`input-provenance.json`); no execution is attributed. Canonical
IR/BTF/images stay in place; raw outputs are compressed.
