# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bounded unknown code-bit writes retain their native storage fields and callback overlays | 0 credited; next WK full run pending | KVM pending |

**72 effects / 46 writer functions**, including three CORE sites in
`__schedule`, `finish_task_switch` and `perf_get_regs_user`, move from global
unknown writes to field effects. Unknown producers survive; erased storage
receives no callable prototype or binding. Partial writes check all source
views; overruns and unknown addresses remain unresolved.

Post-lowering global effects: **24,598 → 24,526**; scoped effects:
**300 → 372**. All call targets, prototypes, sources, dispatches and static
bindings are unchanged. No set closes: **1,600 fields** open, **36 indirect
calls lowered / 3,514 unresolved**, **374 static bindings** open.

[Priority queue](PRIORITY.md): clocksource.read blocks **1,491 CORE / 14,389
image roots**. Latest completed WK 035116: **2,576 admitted / 2,392
closure-complete**. No gain attributed to this change. Compiler suites,
canonical LLVM verification, merged build and native-overlay controls pass;
the baseline fails the new positive control. No execution claimed.

Raw: `results/sc-address-transport-20261009.tar.gz`: `summary.json`,
`checks.json`, `new-scoped-effects.json`, `priority-projection.json`, frozen
sources, before/guarded reports, compiler logs, writer probe and `source.diff`.
The integer-pointer transport probe finds no recoverable native views and
adds no rule. Baseline: `results/sc-asm-call-effects-20261009.tar.gz`.
Canonical inputs stay in place; raw outputs are compressed after verification.
