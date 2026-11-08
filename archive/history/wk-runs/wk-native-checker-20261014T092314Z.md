# Native ABI image with the stricter generic checker

New image **`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`**, BTF-bearing ELF
`bfa8c9a99cbd7713d50b799860a41dc050e7b41d57a94b84b112f2fabcce1d47`, retains P's latest native ABI definition/exports and
replaces only the generic verifier object with committed kernel `215e4ffe8`.
The source bytes match that pin. Linux's ordinary link/BTF/boot tools built
the image; canonical IR, BTF and images were borrowed in place. Configuration
delta is empty; four guest CPUs, 4,096 MiB and verifier budgets stay unchanged.
[Key inputs/results](wk-native-checker-20261014T092314Z.csv). Raw: `results/wk-native-checker-20261014T092314Z/`.

Two real KVM controls are **load-only**: the valid existing U nullable-pointer
fixture admits; the invalid caller rejects at its typed-global argument check.
No program was attached, run or used to reproduce acceptance on an older
checker. A separate boot-only ring-buffer readback reports **1,549 registered
native IDs, return 0**. Compressed commands, serials, payloads, both compiler
and Linux-link logs are retained. These controls verify the image handoff;
they add no BusyBox-function admission or execution credit.

[U's checker/compiler evidence and CSV](../../archive/experiments/u-imports/nullable-trusted-forwarders-20261014/analysis.md)
records nonzero-scalar rejection and NULL precision tracking as added generic
checks, with no budget/analysis weakening. Earlier whole/scoped totals,
including the completed `065004Z` **740 compiled /92 own bodies /77 closures**,
are historical results under their recorded pre-`215e4ffe8` verifier; they
require this stricter-image recheck. That same-root comparison to the prior
scope is −17 compiled, +1 own body, +1 closure; no isolated rule attribution.
[Completed cohort and CSVs](wk-busybox-open-scope-20261014T065004Z-result/analysis.md).

The serialized next 1,012-root run now selects this image and committed
compiler `9f631f46a`, including U's checked nullable forwarding and V's native
pointer-return ABI restoration. P's focused 17/20 compilation recoveries
remain host results until the containing run joins. The queue waits for the
current result/audit and pushed extracts, retains admitted support as real
eBPF, and rechecks actual image/BTF/callee/protocol inputs through P9. Active
scoped and interrupted whole-image inputs were not changed. New BusyBox
admission/closure remains **pending**; native bodies receive no eBPF credit.
