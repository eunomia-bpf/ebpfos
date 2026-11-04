# Switch original scheduler load decay under BusyBox

`--busybox-load` adds Linux's original `__accumulate_pelt_segments` to the
five-entry scheduler/setup group. The component retains the original immutable
32-entry decay table. Both versions execute through actual Linux callers.

Separate native/compiled four-vCPU KVM guests match256 exec results,256 file
cases,256 type cases and eight BusyBox outputs. Eight held exec switches,
eight partial-update reversals and six final registration inverses pass77
checks. Both compiled versions additionally match512 actual native Linux scalar
results each. A fresh preceding scheduler regression passes68 checks.
[Analysis](load-analysis.md), [checks](../../../archive/experiments/rt-component-runtime/native-entry/load-data/checks.csv),
[scalar comparison](../../../archive/experiments/rt-component-runtime/native-entry/load-data/pelt-replay.csv), [runs](../../../archive/experiments/rt-component-runtime/native-entry/load-data/runs.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-load \
  --out results/rt-busybox-load-replay
python3 experiments/rt-component-runtime/native-entry/extract_setup.py --load \
  --run results/rt-busybox-load-replay \
  --regression results/rt-setup-filesystem-regression-20261014-02 \
  --out /tmp/rt-busybox-load-tables
```

The retained image/compiler prerequisites are unchanged. A replay may pass
`--source-group results/rt-busybox-load-20261014-03/source.bc.gz` instead of
reading the original native units. The runner transfers the small native
observation CSV into the later compiled guest; each guest remains a separate
boot. The exit observer and scalar replay are diagnostics, with no replacement
credit. Actual loading/publication/inverses use the existing compiled C runtime.
C++/libbpf bootstrap preparation, general source effects and all-user layout
migration remain open.
