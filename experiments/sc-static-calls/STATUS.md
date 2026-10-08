# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings and dispatch; initializer/store/registration/copy effects; native object, clear and assembly memory summaries | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Named-register intrinsics affect register state, preserving their instructions and conservative LLVM ordering attributes | 0 credited; next WK full run pending | Existing compiler controls and canonical LLVM verification pass; KVM pending |

Latest rule excludes **795 register writes / 870 reads** from callback storage
effects; **60 writes / 76 reads** occur in 30 core functions, including mutex,
scheduling, allocation and TLB paths. Unknown register values stored or called
as callbacks stay unresolved; callback address observations prevent encoding.
The existing discovery ranked register writes at 671 core sites before file
assembly; current counts above come from the measured product pipeline.

**36 indirect calls lowered / 3,514 unresolved**, unchanged. No whole-image
binding set became closed; unclassified writes fall **37,649 → 36,854**.
Field and static binding rows are unchanged.
WK reference: **1,759 admitted / 1,648 closure-complete** (055751).
No admission or execution increase is credited.

The [ranked queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**) and core callbacks; APIC read blocks **8,789 compiled
functions**. Counts overlap and measure priority, not admission. Their unknown
writers and update destinations remain open.

Raw: `results/sc-register-state-20261008.tar.gz`: `summary.json`,
`register-state-effects.json`, `source-call-effect-priority.json`, `compare.py`,
before/after binding reports, `before-after-control.json`, compiler controls
and verification logs (including the corrected control report-schema failure).
Canonical IR/BTF/image paths are referenced; assembly plugins are the frozen
WK 055751 snapshots. Earlier evidence remains in committed report history and
`results/sc-callback-clears-20261008.tar.gz`.
