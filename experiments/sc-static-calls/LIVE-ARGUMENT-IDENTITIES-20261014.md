# Live source argument identities

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Refuse an erased source formal as the identity of a live optimized pointer | 122 indirect-call roots + 93 admitted controls; one source identity repaired | 0; WK pending | Not run; object-type suite and eight new controls pass |
| Callback-field comparison | Complete 11-function source-field group, 13 calls | 0; one additional field/prototype recovered | Host source query only |

An optimized pointer can retain its LLVM argument position while referring to
a different source object. `__uart_start`'s erased `uart_state` formal formerly
typed its live `uart_port` input. The generic rule refuses that stale identity;
the retained local declaration recovers `uart_ops.start_tx`. All 93 admitted
controls retain identical argument facts. Explicit compiler mappings and unused
inputs retain their previous behavior. No target set closes: other writers remain.

Paired queries read canonical IR/BTF in place, with coherent compiler snapshot
`eb81cd3cf` plus this change; other bodies remain lazy. WK's prepared derivative
retired before the queries. This canonical source stage differs from the preceding
prepared-IR report (13 rather than 14 calls); no cross-stage delta is claimed.
M2's existing source reachability ranks the repaired function at **0 CORE /
17 image / 4 BusyBox**, an overlapping priority count. The largest current
indirect group remains 75 unknown-writer roots (1,581 / 14,887 / 852 in the
[preceding ranking](DUPLICATE-READ-DOMAINS-20261014.csv)). Latest WK `181433Z`
retains 78/1,012 closures, with no own-body admission gains or losses; its
122 indirect roots and normalized groups are unchanged. Whole-image acceptance
belongs to WK. [Key counts and scoped calls](LIVE-ARGUMENT-IDENTITIES-20261014.csv).
Raw queries, complete tools, controls and withheld zero-gain embedding diagnostics:
`results/sc-live-argument-identities-20261014/evidence.tar.gz`. No new KVM run.
