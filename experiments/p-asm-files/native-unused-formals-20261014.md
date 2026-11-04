# BusyBox retained native ABI regressions

WK’s [compilation checkpoint](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T065004Z-compiler-checkpoint.md)
reports 20 losses at nine newly retained prototypes; none was previously
own-body admitted. One generic native export removes parameters with **no
executable uses**, copying the original instructions into a C entry with
retained live types/attributes. Removed LLVM/source annotations or explicit
contracts refuse. No missing argument is supplied to a call.

| Group | BusyBox roots | Newly compiled | Newly admitted |
|---|---:|---:|---|
| `slab_alloc_node` | 8 | 8 | WK pending |
| `flush_sigqueue_mask` | 2 | 2 | WK pending |
| `inherit_task_group`, `file_tty_write` | 2 | 2 | WK pending |
| Five refused interfaces | 8 | unmeasured | unmeasured |

[Named roots/refusals](native-unused-formals-20261014.csv),
[counts and identities](native-unused-formals-20261014-summary.csv).
All 12 affected original roots compile **0 → 12** on identical extracted IR
and WK’s frozen `e88632190` compiler; only image/definition changes.
Thirteen generic controls and one 4,096-case **host** result/store differential
pass. Audits preserve all 1,086 original functions/declarations in four
modules; four image BTF prototypes match their live arities.

One owned, bounded **KVM registration-only boot** returns 0 for **1,549 IDs**;
no native entry execution or caller admission is claimed. Availability stays
1,410/1,480. WK next image: `.build/p-regression-native-20261014/image`, SHA256
`47d1931e89a356e7a79b31dbbb13a9d38df20759456201e02081ff2533407ce3`; definition:
`experiments/p-asm-files/native-unused-formals-20261014.def`.
Prior mutex/count exports stay. V retains live pointer/layout/extent checks;
SC retains indirect target closure. No verifier, budget or KOperation change.

Raw: `results/p-regression-native-20261014/`: compressed controls,
paired caller lowerings, body audits, BTF readback, build logs and guest
receipt. Generated members were moved into `.build`; canonical inputs were
borrowed in place. Raw stays until this analysis and CSVs are pushed.
