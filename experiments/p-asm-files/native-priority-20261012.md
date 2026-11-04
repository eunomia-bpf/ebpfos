# P native boundaries on BusyBox paths

[CSV](native-priority-20261012.csv) joins all **ten** P entries in WK's
[declared ranking](../../archive/history/wk-runs/wk-native-set-accounting-20261012.md)
to original prototypes, closed sequences and smaller leaf candidates for SC/WK.
Start with `strncpy_from_user` (`do_getname`) and `strnlen_user` (`copy_strings`);
both source callers occur in the saved BusyBox trace. Keep the entire native
user-access/fault window and a user-address argument that grants no eBPF reads.

| Rule / boundary | Functions newly admitted | Differential test |
|---|---:|---|
| User strings / zero check: original three out-of-line functions | 0 claimed | Pending registration; preserve distinct length, fault and partial-write results |
| CR4: original pinning/retry body | 0 claimed | Pending SC/WK |
| GS base: original IRQ-disabled `noinstr` body | 0 claimed | Pending SC/WK; keep both SWAPGS operations together |
| IRQ / idle: original restore, halt, buffer-clear and monitor/wait leaves | 0 claimed | Pending SC/WK; preserve saved IF and STI/wait adjacency |
| CPU offline: original nonreturning halt boundary | 0 claimed | Pending SC/WK; retain terminal continuation and CPU-offline context |

Readback uses retained `results/wk-history/wk-20261012T115821Z.tar.gz`
(`functions.tsv.gz`, original-name verdicts and compiler checkpoint) and
`canonical-executed.tsv`: **1,012 historical names**, all joined. Each entry
is reached by 679 compiled trace roots, except GS base (680); these overlapping
source-dependency counts are not execution or projected admission. The older
trace does not establish current paths. Original-root reach agrees with WK's
compiler checkpoint; the CSV retains WK's separately scoped final ranking.

No compiler, guest, new KOperation or registration was run. WK's current
hub board still admits `_copy_from_user`; its full wave remains pending.
