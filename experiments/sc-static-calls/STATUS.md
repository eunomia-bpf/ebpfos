# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve native caller storage views through private pointer parameters | 0 credited; next WK full run pending | KVM pending |

The baseline incorrectly excluded a callback overlay using a private
parameter's data type. Analysis now checks every actual incoming byte span
and its native parent views, plus the formal declaration. Unknown, cyclic,
external and overrunning inputs remain open; incomplete proofs publish no
partial field effects. LLVM instructions and memory attributes are preserved.

Post-lowering analysis restores **1,439 unknown writes / 327 functions**,
including **217 effects / 67 CORE functions**. Seventeen formerly scoped
writes remain global without a complete incoming-storage proof. Global
effects: **23,535 → 24,974**; scoped unknown writes: **317 → 300**.
No target set closes: **1,600 fields** open, **36 indirect calls lowered /
3,514 unresolved**, **374 static bindings** open. Call-owner/field/target
projections and static reports match the baseline.
[Priority queue](PRIORITY.md): clocksource.read still blocks **1,491 CORE /
14,389 image roots**. Latest completed WK: **2,495 admitted / 2,338
closure-complete**; no gain attributed.

Both compiler suites, native-type controls, canonical LLVM verification and
merged compiler build pass. Baseline build passes; its new caller-overlay
control fails. No execution claimed.

Raw: `results/sc-private-input-domains-20261009.tar.gz`: `summary.json`,
`checks.json`, comparison scripts/effect deltas, before/guarded reports,
`priority-projection.json`, frozen sources, compiler/control/suite logs and
`source.diff`. Initial test variable name collision and corrected build logs
retained. Baseline: `results/sc-assembly-write-domains-20261009.tar.gz`.
Canonical inputs stay in place; expanded outputs removed after archive audit.
