# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Complete stack storage layouts constrain effects independently of pointer-member pointee graphs; call prototypes remain exact | 0 credited; next full WK pending | Not executed |
| Earlier native storage, SSA, varargs and register-effect rules | 0 credited; WK attribution pending | Not executed |

Canonical unassigned writes: **22,666 → 22,238**. **444 resolved in 66
writers**, including **83 CORE sites in 13 writers**; **16 additional uncertain
writes retained**, none in CORE. Six callback writes become scoped;
56 additional complete callback clears contribute NULL. Binding entries retain
additional writers for `callback_head.func` and `xa_state.xa_update`.
All **1,608 field sets / 374 static bindings remain open**, and **3,514 call
sites remain unresolved**. Known targets, prototypes and dispatches are unchanged.

Both compiler suites, canonical LLVM verification and the merged product build
pass. The new control fails against the previous analysis; it preserves callback
bytes, unknown writes, allocation bounds and unresolved call identities.
APIC read (**8,860 compiled closures blocked**) and the clock read path
(**8,855**) remain first in [the ranking](PRIORITY.md). No admission increase
or execution is attributed to this rule. WK 121314 reports **2,717 own-body
admitted / 2,520 closure-complete** and 31 losses assigned to U/V, none to SC;
WK 151459 stock admission remains pending.

Raw: `results/sc-core-write-provenance-20261009.tar.gz`: `summary.json`,
`checks.json`, `decision.json`, `effects-delta.json`, `call-effects-delta.json`,
`regression-review.json`, before/guarded reports, compiler snapshots, controls,
`source.diff`, inspection output and retained diagnostic failures. The combined
stack/bitfield candidate in `combined/` changes only outside-CORE effects and
stays deferred. `input-provenance.json` records the pre-existing P ELF used for
both sides and its difference from canonical native `vmlinux`. Canonical
IR/BTF/images stay in place; raw outputs are compressed.
