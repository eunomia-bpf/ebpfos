# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain native source types through MC-decoded pointer loads and exact integer-to-pointer transport | 0 credited; next WK full run pending | Both compiler suites, canonical LLVM verification and merged product build pass; KVM pending |

Unclassified writes: **35,312 → 34,121**: 1,183 more data writes, six identified
callback stores and two calls whose known callees supply their effects. Data effects change
in 1,014 functions, 109 in CORE, including **123 additional core writes**.
The rule checks the complete load and its ELF relocation against its source
operand, then retains that slot's BTF pointee. Modified values, addends,
extra instructions and unbound operands remain unknown. No memory authority
is granted. The expanded control fails on the baseline and passes with the rule.

Two restart-system-call sites now resolve to `struct restart_block.fn`, with
four stored targets; `futex_wait_restart` and `hrtimer_nanosleep_restart` were
previously missed. Their prototypes match the field. Unattributed writers
still keep it open. All static bindings are unchanged:
**36 indirect calls lowered / 3,514 unresolved**. No additional set closes.
The [ranked queue](PRIORITY.md) still starts with clocksource reads:
**1,491 CORE roots / 14,389 image roots**, followed by fwnode and PMU calls.
WK 151701 reference: **2,255 admitted / 2,095 closure-complete**;
no gain is attributed to this rule.

Raw: `results/sc-machine-pointer-loads-20261008.tar.gz`: `summary.json`, `checks.json`,
`data-owner-deltas.json`, `field-deltas.json`, `call-deltas.json`, before/after
binding reports, compiler controls, baseline failure, initial control corrections,
the ineffective pointer-only candidate, `source.diff`, frozen sources,
plugins and identities. Canonical inputs are referenced without copies.
Baseline: `results/sc-guarded-effects-20261008.tar.gz`.
