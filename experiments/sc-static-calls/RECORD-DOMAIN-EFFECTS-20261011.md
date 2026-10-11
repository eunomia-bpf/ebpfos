# Core printk record effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exclude writes through a wrapping record index only when the complete native record and every retained enclosing domain contain data; preserve code-value transport | Pending WK; 14 false unresolved write effects removed in six CORE bodies (19 → 5): eight assembly accesses, six stores | Six source bodies LLVM-verified with identical IR; existing static/indirect suites and native-record boundary controls pass; no KVM |

These printk bodies reach 14,345–14,350 overlapping image roots in M2's saved
`132432` CORE graph. APIC read and clock remain first: 12,131 and 12,126
blocked compiled closures in completed WK; other unknown writes/updates keep
their sets open. Completed `111520` gives 2,962 own-body / 2,734 closure-complete,
with no SC-owned admission loss. This rule awaits WK's next full run.

Unknown wide indices still supply no field identity. The access must fit a
gcd(stride, 2^64) alignment cell, with complete matching physical/native layout.
Callback unions, code elsewhere in a parent, erased code, typed callable
parameters and displaced assembly outputs remain protected. No instructions,
addresses, allocation bounds or verifier permissions change.

[Key data](record-domain-effects-20261011.csv). Raw
`results/sc-record-domain-effects-20261011/`, compressed after publication to
`results/sc-record-domain-effects-20261011.tar.gz`, retains the frozen compiler,
paired six-body queries, logs, controls and hashes. Canonical IR/BTF are
referenced in place; only these six bodies were materialized. No full batch
or closure fixture was run. An ELF-BTF query is retained but discarded because
that shared ELF differs from saved native BTF; the final pair uses `vmlinux.btf`.
The new callback control initially lacked its added BTF FUNC lookup entry;
its corrected setup retains the same source prototype and safety refusals.
