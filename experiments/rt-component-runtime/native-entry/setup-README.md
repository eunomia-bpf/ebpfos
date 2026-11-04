# Switch directory flags and mapping accounting under BusyBox

The compiled runtime now loads and switches two additional admitted originals:
`d_op_flags` and `vm_stat_account`. One object per version contains their closed
direct-call graphs. Actual BusyBox tasks execute both versions; accounting
updates the live process's `mm_struct` fields in place.

Separate native/compiled KVM guests match256 file cases,256 directory/symlink
cases and eight32-line BusyBox outputs. Eight held calls and eight failed
partial updates pass48 checks. A fresh earlier-filesystem lifecycle replay
passes119 checks on the same image. [Analysis](setup-analysis.md),
[checks](../../../archive/experiments/rt-component-runtime/native-entry/setup-data/checks.csv), [counts](../../../archive/experiments/rt-component-runtime/native-entry/setup-data/counts.csv),
[timings](../../../archive/experiments/rt-component-runtime/native-entry/setup-data/timings.csv), [attempts](../../../archive/experiments/rt-component-runtime/native-entry/setup-data/attempts.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-setup \
  --out results/rt-busybox-setup-replay
python3 experiments/rt-component-runtime/native-entry/extract_setup.py \
  --run results/rt-busybox-setup-replay \
  --regression results/rt-setup-filesystem-regression-20261014-02 \
  --out /tmp/rt-busybox-setup-tables
```

The runner restores the measured fixture tool from final run04, with its fixed
C++ source/build snapshot. Compiler bundles and the image are the preceding
runtime's retained prerequisites. `--source-group` accepts the small retained
`source.bc.gz` if the original native units have retired. Python orchestrates;
actual loads, publications, reversal and registration inverses execute in the
existing compiled C runtime. ELF/BTF/map preparation remains C++/libbpf
bootstrap work; complete after-handoff preparation stays open. Layouts stay
unchanged.
