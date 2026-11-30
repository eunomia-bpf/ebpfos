# BusyBox kernel measurement

This family records whole-image own-body admission, complete call closures and shared dependency rankings. The retained cohorts are in [STATUS.md](STATUS.md) and [CORE.md](CORE.md).

| Report | Scope |
|---|---|
| [STATUS](STATUS.md) | Share of configured-image functions whose whole call closure is compiled and admitted, with no external native dependency |
| [CORE](CORE.md) | Common dependencies ranked by the number of image closures containing them |
| [IDIOMS](IDIOMS.md) | Frozen pre-batch observations; each blocking idiom in the entire closure must be handled |
| [REPIN](REPIN.md) | Historical canonical-input handoffs and matching-scope corrections |

Canonical IR, BTF and images remain under `/workspaces/canonical/`; reports reference those assets. Per-function tables retain their original cohort association; documentation does not launch a compiler/verifier batch.

Open: admission of the common core, missing source bodies/bindings and complete indirect target sets. Individually admitted functions, fixtures and native-route execution do not establish closure coverage or an eBPF kernel boot. The current implementation plan owns prototype scope and switching work.

The full former README below retains every command, report link, measurement distinction and historical reproduction detail. Current execution/admission evidence is linked from STATUS; no new runtime result is claimed by this documentation cleanup.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#readme).

## Recorded cohort and one control run

Run `wk-20261010T222602Z` records2,958own-body admissions and2,737closure-complete definitions out of20,965. The frozen core has73admitted/59closed definitions. [Counts](STATUS-222602-counts.csv) and [status](STATUS.md) distinguish these units;the table does not provide a queue job identifier. Entry execution and a complete eBPF boot were not tested by that census.

Run the existing first-stop classification controls:

```sh
python3 -m pytest -n4 experiments/wk-busybox-open/test_first_stop.py
```

This is a host analysis/control run,not a replay of historical KVM admissions. Exact census replay needs the retained source/image/compiled-input set. Original raw data is `results/wk-20261010T222602Z/`;the status record names its canonical IR,BTF and guest identity. Own-body proof and closure proof remain separate from runtime invocation.
