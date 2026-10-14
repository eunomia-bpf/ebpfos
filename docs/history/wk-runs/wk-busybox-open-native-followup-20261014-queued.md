# Queued native regression follow-up

P's committed `a2756fda9` image `1442fe9194dc` supersedes the queued regression
image. Actual image readback matches its handoff; configuration delta is empty.
All prior mutex/count and live-formal exports remain. Two more native interfaces
restore compilation of five original roots on the same `e88632190` compiler;
[P's named results and CSVs](../../../experiments/p-asm-files/native-unused-followup-20261014.md)
bring the focused total to **17 of 20 preceding compilation losses recovered**.
Three roots remain behind live specialization/mapping stops in
`__timekeeping_advance`, `pcpu_block_refresh_hint`, `preload_this_cpu_lock`.
These are host results; **WK admission and closure remain pending**.

[Queued inputs/counts](wk-busybox-open-native-followup-20261014-queued.csv).
The next 1,012-root scoped run retains compiler `d7d0f8a128`, two compiler
workers, six host preparation workers and one KVM worker. Guest four CPUs,
4,096 MiB and verifier limits stay unchanged. Newly admitted predecessor
support remains real eBPF, reverified on the actual image/BTF/protocol. Native
bodies receive no eBPF credit; P9 distinguishes full callee objects and inputs.

The queue still waits for `065004Z`'s complete audited result and pushed
analysis/extracts. Only the idle queue controller restarted to load the new
plan; active scoped preparations and the interrupted whole-image checkpoint
remain unchanged. Final gains/losses compare the actual predecessor; differing
image/compiler/boundary do not establish per-rule attribution.
Raw metadata build command/log, old/new plans and activation:
`results/wk-busybox-open-scope-20261014T065004Z/next-native-followup/`.
The C++ reader emits metadata only; no new WK KVM call, canonical input copy,
verifier/budget change or KOperation accompanies this host handoff.
