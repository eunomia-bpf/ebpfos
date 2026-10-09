# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bound unknown writes to every callback field overlapping the complete native span | 0 credited; next WK full run pending | KVM pending |

**304 writes in 170 functions** now have field domains, including
**43 effects in 24 CORE functions**. Their values remain unknown; no effect
is discarded. Array instances share the nominal field; every union alternative
is included. Partial slots stay open, and erased inputs, unsupported storage
and overruns retain global effects. Unknown field effects propagate through copies.

Globally unattributed writes: **22,319 → 22,015**. The fields include
`callback_head.func` (**105 effects**), allocator overlays and `hrtimer.function`.
Discovery records **1,600 nominal fields**, all open. No target set closes:
**36 indirect calls lowered / 3,514 unresolved**, **374 static bindings** open.
Call-owner/field/target projections and the static report match the baseline;
the [ranked CORE queue](PRIORITY.md) is unchanged.
Latest completed WK: **2,382 admitted / 2,228 closure-complete**; no gain attributed.

Both compiler suites, extended native-type controls, canonical LLVM verification
and merged compiler build pass. Extended controls fail on the baseline.
Initial copy/clear assertions expected global effects; revised assertions check
exact affected fields and preserve rejection. No execution claimed.

Raw: `results/sc-enclosing-source-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, `compare.py`, `priority-projection.json`, scoped/retained effects,
before/guarded reports, CORE membership, frozen sources, controls, compiler/suite
logs, `source.diff` and source-view diagnostics. Initial failed test log retained.
Baseline: `results/sc-native-source-contracts-20261009.tar.gz` (guarded reports).
Canonical inputs stay in place; expanded outputs removed.
