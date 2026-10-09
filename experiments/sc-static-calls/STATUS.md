# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Classify CPUID and counter queries as register effects | 0 credited; next WK full run pending | KVM pending |

Decoded `CPUID`, `RDTSC`, `RDTSCP` and `RDPMC` do not access callback memory.
Complete instruction streams still retain memory accesses and invalidate
addresses held in overwritten registers. Alternatives, calls, unknown bytes
and unsupported exception metadata retain their existing refusals. Source
instructions and LLVM ordering attributes are preserved; query values do
not acquire a callable prototype.

Analysis excludes **199 false global write effects / 114 functions**,
including **11 effects / seven CORE functions** (`native_sched_clock`,
`ktime_get` and other time/delay functions). Post-lowering global effects:
**24,974 → 24,775**; scoped unknown writes remain **300**.
No target set closes: **1,600 fields** open, **36 indirect calls lowered /
3,514 unresolved**, **374 static bindings** open. Call-owner/field/target
projections and static reports match the baseline.
[Priority queue](PRIORITY.md): clocksource.read still blocks **1,491 CORE /
14,389 image roots**. Latest completed WK: **2,495 admitted / 2,338
closure-complete**; no gain attributed.

Both compiler suites, native-type and register-effect controls, canonical
LLVM verification and merged compiler build pass. The baseline builds but
fails the new query control. Indexed-write probe: 18 candidates, zero CORE;
that rule was not added. No execution claimed.

Raw: `results/sc-register-state-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, comparison scripts/effect deltas, before/guarded reports,
`priority/`, `priority-projection.json`, `indexed-probe/`, frozen sources,
compiler/control/suite logs and `source.diff`.
Baseline: `results/sc-private-input-domains-20261009.tar.gz`.
Canonical inputs stay in place; expanded outputs removed after archive audit.
