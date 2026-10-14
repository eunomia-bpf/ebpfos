# BusyBox formatted native bindings

| Rule/group | Size | New call bindings | Newly admitted | Differential |
|---|---:|---:|---|---|
| Literal formats, recovered GP words | 40 BusyBox roots / 58 calls | 25 on 21 roots | WK pending | 4,096 host return/store pairs, differences0 |

[Counts/identities](formatted-bindings-20261014.csv),
[all calls/refusals](formatted-bindings-20261014-calls.csv),
[scoped callers](formatted-bindings-20261014-callers.csv).
One generic frame reader restores actual values. Fixed C entries enforce
literal formats; stock `__str` checks format/string bounds. Pointer conversions,
mutable/dynamic strings and wide profiles remain unresolved. Original `_printk`
and241 definitions/declarations remain unchanged; all1,563 old BTF graphs match.
No verifier, budget or KOperation change.

Owned KVM: **1,588 IDs, registration0**; readonly-string load0, mutable-string
load−13. Three guests total, including the retained wrong-program-type attempt;
all reclaimed. No program or Linux entry executes. Generic host controls include
six refusals and five mismatched-format returns before the formatter. Full
40-root compilation preserves23, gain/loss0; it adds no Linux admission credit.

WK image `.build/p-formatted-bindings-20261014/image`, SHA256
`c64c4b98d385e4001d3e87985974c28e5bd28d295da153dd30df130294f8cb4b`; definition `formatted-bindings-20261014.def`.
SC retains indirect/callback bindings; V retains caller ABI/type work and
unsupported pointer profiles. Compressed raw `results/p-formatted-bindings-20261014/`
keeps initial/corrected JSON ownership, failed PIC link, stale-binary host attempt,
original audits, BTF readback, KVM triplets and both compiler arms. Canonical
inputs are borrowed; raw remains until this analysis and CSVs push.
