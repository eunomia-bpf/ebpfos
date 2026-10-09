# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Native SysV varargs descriptor memory effects | 0 credited; next full WK pending | KVM pending |
| Decode PKRU register effects from complete instruction bodies | 0 credited; next full WK pending | KVM pending |
| Strided scalar global accesses: deferred | 0; candidate not applied | Existing overrun control fails |

Varargs: **23,718 → 23,553** unassigned effects; **165 resolved**, including
**25 CORE sites in 13 functions**. Both compiler suites, canonical LLVM
verification and the merged compiler build pass. The same new control fails
against the previous analysis. Callback overlays, copy reads, overruns and
unsupported ABIs remain unresolved; source intrinsics stay intact.

All **1,604 field sets / 374 static bindings** remain open; **3,514 IR call
sites** remain unlowered. Known targets, prototypes, producers and dispatches
are unchanged. APIC read and `clocksource.read` remain the first hubs in
[the ranking](PRIORITY.md). No execution or admission increase claimed.

Raw: `results/sc-varargs-effects-20261009.tar.gz`: `summary.json`, `checks.json`,
`removed.json`, before/guarded reports, compiler snapshots, controls, ABI probe,
`source.diff`. Prior rules: `results/sc-register-state-effects-20261009.tar.gz`;
deferred indexing: `results/sc-indexed-field-effects-20261009.tar.gz:decision.json`.
Canonical IR/BTF/images stay in place; raw outputs are compressed.
