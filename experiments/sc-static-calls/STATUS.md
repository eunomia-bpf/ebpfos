# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Single direct assembly call uses its complete zero-argument C/BTF body's effects | 0 credited; next WK full run pending | KVM pending |

MC instructions and the exact ELF call relocation establish the callee.
A normal caller frame and genuine current-stack input are required.
Body stores and unresolved effects remain recorded; reads stay opaque.
Source instructions and attributes are preserved. Mixed/literal streams,
arguments, incompatible prototypes and unavailable bodies remain unresolved.

Whole-image analysis removes **133 duplicate unknown writer effects / 66
functions**, including **34 sites / 11 CORE functions**. Post-lowering global
writer effects: **24,731 → 24,598**; scoped unknown writes remain **300**.
All callback sources, targets, prototypes and dispatch projections survive;
static reports match. No set closes: **1,600 fields** open, **36 indirect
calls lowered / 3,514 unresolved**, **374 static bindings** open.

[Priority queue](PRIORITY.md): clocksource.read still blocks **1,491 CORE /
14,389 image roots**. Latest completed WK 035116: **2,576 admitted / 2,392
closure-complete**, **2,158 indirect-call failures / 127 unresolved-binding
failures**. No gain attributed to this analysis change.

Both compiler suites, canonical LLVM verification and merged compiler build
pass. New compiler controls retain a real callee callback store and an opaque
external effect; frame, stack-input, prototype, body and instruction-stream
refusals pass. The baseline fails the positive control. No execution claimed.

Raw: `results/sc-asm-call-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, `removed-global-effects.json`, `priority-projection.json`,
before/guarded reports, frozen sources, compiler/control/suite logs, MC probe
and `source.diff`. Setup corrections retained. Baseline and ranking:
`results/sc-readonly-stack-effects-20261009.tar.gz`.
Canonical inputs stay in place; expanded outputs removed after archive audit.
