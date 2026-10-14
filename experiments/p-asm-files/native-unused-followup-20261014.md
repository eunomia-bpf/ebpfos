# BusyBox native-formal regression follow-up

| Rule/group | BusyBox roots | Newly compiled | Newly admitted |
|---|---:|---:|---|
| Wholly unused readonly formal: `shmem_get_folio_gfp` | 3 | 3 | WK pending |
| Exact Boolean debug conversion: `__free_slab` | 2 | 2 | WK pending |

[Named paired results](native-unused-followup-20261014.csv),
[counts/identities](native-unused-followup-20261014-summary.csv).
Two native interfaces exported together; five unchanged original roots compile
**0 →5** on identical extracted IR and WK’s frozen `e88632190` compiler.
Together with the [preceding step](native-unused-formals-20261014.md), focused
checks recover17/20 compilation losses. Remaining interfaces:
`__timekeeping_advance`, `pcpu_block_refresh_hint`, `preload_this_cpu_lock`;
each has live specialization/mapping that unused-formal projection cannot
establish. No containing-run delta or caller admission is claimed.

Eighteen generic controls pass, including one new **8,192-case host Boolean
result/store differential** and the existing4,096-case comparison. Audits
preserve397 functions/declarations. Actual image BTF retains both live
prototypes, including `_Bool`. All removed preconditions/source/explicit
contracts still refuse; executable Boolean bits and zeroext stay unchanged.
No missing value is supplied to a call.

One owned, bounded **KVM registration-only boot** registers **1,549 IDs,
return0**; no entry execution. WK image:
`.build/p-native-unused-followup-20261014/image`, SHA256
`1442fe9194dc6a20136ef89b23ae96877569dc5dc55cb0d4b59679bd257a6bca`; definition
`experiments/p-asm-files/native-unused-followup-20261014.def`.
Prior exports and availability1,410/1,480 stay. V keeps live pointer/layout
checks; SC keeps indirect sets. No verifier, budget or KOperation change.

Raw `results/p-native-unused-followup-20261014/`: compressed controls,
paired lowerings, audits, BTF readback and build/guest receipts. An initial
readback before link completion fails; retained failure and final success are
separate. Canonical inputs/prior selected units are borrowed; generated
members live in `.build`. Raw stays until this analysis and CSVs are pushed.
