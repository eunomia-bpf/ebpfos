# BusyBox kernel measurement

The current phase is whole-image compilation and stock admission, owned by WK. M2 derives closure-complete coverage and ranks the shared core; current results are in [STATUS.md](STATUS.md) and [CORE.md](CORE.md).

| Report | Scope |
|---|---|
| [STATUS](STATUS.md) | Share of configured-image functions whose whole call closure is compiled and admitted, with no external native dependency |
| [CORE](CORE.md) | Common dependencies ranked by the number of image closures containing them |
| [IDIOMS](IDIOMS.md) | Frozen pre-batch observations; each blocking idiom in the entire closure must be handled |
| [REPIN](REPIN.md) | Historical canonical-input handoffs and matching-scope corrections |

Canonical IR, BTF and images remain under `/workspaces/canonical/`; reports reference those assets. WK per-function results are joined by `join_wk.py`. No M2 whole-image compiler/verifier batch runs.

Open: admission of the common core, missing source bodies/bindings and complete indirect target sets. Individually admitted functions, fixtures and native-route execution do not establish closure coverage or an eBPF kernel boot. The current implementation plan owns prototype scope and switching work.

The full former README below retains every command, report link, measurement distinction and historical reproduction detail. Current execution/admission evidence is linked from STATUS; no new runtime result is claimed by this documentation cleanup.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#readme).
