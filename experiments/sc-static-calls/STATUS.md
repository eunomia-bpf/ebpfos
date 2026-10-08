# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings; initializer/store/registration effects; closed-call dispatch; source views and memory-effect analysis | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Complete native callback slots copied by `memcpy` / `memmove` contribute source field effects | 0 credited; next WK full run pending | Copy, prototype, span and observer compiler controls pass; KVM pending |
| Static updates and probe registrations use the same typed field effects as indirect calls, with summaries for actual initializer objects | 0 credited; next WK full run pending | Copied static-update targets and object separation controls pass; KVM pending |

Latest rule recovers **53 target memberships in 15 PMU bindings** previously
missing from their native record-copy producers. No target membership is
removed. Read-only objects retain exact initializer values; unknown writers
and update destinations remain open. Compiler controls and canonical LLVM
verification pass.

**36 indirect calls lowered / 3,514 unresolved**, unchanged;
**45,351** unclassified memory effects remain. APIC read retains its two known
targets and stays open. WK reference: **1,759 admitted / 1,648 closure-complete**
(055751); no admission or execution increase is credited.

The [ranked core queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**), then core callback fields including PMU enable
(**1,479 / 14,336**). APIC read blocks **8,789 compiled functions**. Counts
overlap and measure priority, not admission.

Raw: `results/sc-shared-call-effects-20261008.tar.gz`: `summary.json`,
`changed-bindings.json`, `changed-fields.json`, before/after binding reports,
`copy-control-comparison.json`, compiler controls and verification logs.
Canonical IR/BTF/image paths are referenced; assembly plugins are the frozen
WK 055751 snapshots. Earlier evidence is in committed report history and
`results/sc-callback-transfers-20261008.tar.gz` (32 transfers, 135 binding entries),
`sc-register-effects-20261008.tar.gz` and `sc-data-spans-20261008.tar.gz`.
