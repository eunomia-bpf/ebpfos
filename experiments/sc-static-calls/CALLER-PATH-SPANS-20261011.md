# Private caller paths constrain source spans

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve each closed private caller's scalar inputs when checking dominating access/PHI edges; propagate only valid-width shifts | Pending WK's next containing full run; two additional source stores recovered in the leading printk writer | Pending KVM/native comparison; compiler controls only |

`put_dec_trunc8` leads the [WK/M2 writer ranking](PRIORITY.md): 1,615 CORE
members / 14,931 source image roots reach it. Its four-byte-buffer caller
cannot take the later decimal-output paths. The C++ rule proves that from
actual scalar ranges and existing CFG edges, then retains every feasible
caller's complete storage views. Public/escaped inputs, cyclic conditions,
unknown selectors and callback overlaps remain obligations; IR is unchanged.

The same six-body canonical query as the [returned-buffer step](RETURNED-BUFFER-SPANS-20261011.md)
recovers its two remaining store classifications; the other 56 rows agree.
The frozen baseline fails the new positive; the candidate passes both
existing binding suites and direct/PHI controls for unknown, public, escaped,
frozen, cyclic, pointer-comparison and feasible callback inputs.
This scoped result does not replace WK's complete writer ledger or close
APIC/clock bindings while other unknown effects remain. WK `175901` remains
2,784 closure-complete, with no SC-owned admission regression.

[Key CSV](caller-path-spans-20261011.csv). Raw:
`results/sc-caller-guards-20261011/`, compressed as
`results/sc-caller-guards-20261011.tar.gz`; queries, compiler snapshots,
boundary checks and failed-control repairs retained. No guest or image batch.
