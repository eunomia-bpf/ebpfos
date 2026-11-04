# Queued native ABI regression image

P's committed `31e1ef222` image `47d1931e89a3` supersedes the queued count-bulk
image. Actual image readback matches P's handoff and configuration delta is
empty. It retains the mutex/count exports and registers 1,549 native IDs.
[P's named caller results and CSVs](../../../experiments/p-asm-files/native-unused-formals-20261014.md)
recover **12 of the 20** preceding source-ABI compilation losses on the frozen
`e88632190` compiler; eight roots remain behind five explicitly refused
interfaces. These are host compilation results: **WK admission and closure
remain pending**. Original native bodies receive no eBPF admission credit.

[Queued inputs/counts](wk-busybox-open-native-regressions-20261014-queued.csv).
The next scoped run retains compiler `d7d0f8a128`, two compiler workers, six
host preparation workers and one KVM worker; guest four CPUs, 4,096 MiB and
unchanged verifier budgets. Newly admitted predecessor support stays real
eBPF and is reverified on this actual image/BTF/protocol. P9 caches preserve
those distinctions. No source unit or root in the active scoped run changes;
the original whole-image checkpoint and resume watcher keep their inputs.

The serialized queue still waits for `065004Z`'s complete audited 1,012-root
result and pushed analysis/extracts. Only its idle queue controller was
restarted to consume the new plan. Final named gains/losses will compare the
actual predecessor; changed image/compiler/boundary give no isolated rule
attribution. Raw metadata compiler command/log, old/new plans and activation:
`results/wk-busybox-open-scope-20261014T065004Z/next-regression-native/`.
The C++ definition reader emits metadata only. No new WK KVM call, canonical
IR/BTF/image copy, verifier change, budget change or KOperation was made for
this handoff.
