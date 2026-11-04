# Switch original argument-stack limits under BusyBox

`--busybox-exec` extends the directory/accounting component with Linux's original
`bprm_stack_limits`. The body calculates the space for arguments and environment
and writes the live `linux_binprm.argmin`. One component object per version
contains all three entries; the existing compiled C runtime loads, publishes,
reverses failed updates and removes their registrations.

Separate native/compiled four-vCPU KVM runs match256 file cases,256 type cases,
256 real exec results and eight BusyBox outputs. Eight old exec calls are held
across switches; eight partial updates reverse. All61 checks pass. A fresh
preceding two-entry setup regression passes48 checks. [Analysis](exec-analysis.md),
[checks](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/checks.csv), [exec results](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/exec-cases.csv),
[timings](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/timings.csv), [runs](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/attempts.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-exec \
  --out results/rt-busybox-exec-replay
python3 experiments/rt-component-runtime/native-entry/extract_setup.py --exec \
  --run results/rt-busybox-exec-replay \
  --regression results/rt-setup-filesystem-regression-20261014-02 \
  --out /tmp/rt-busybox-exec-tables
```

The image/compiler prerequisites are those of the preceding setup run.
`--source-group results/rt-busybox-exec-20261014-03/source.bc.gz` reuses the
small selected source if the original native units have retired. It never
copies the canonical IR, BTF or image. Python orchestrates and extracts reports;
publication policy remains verified compiled C. C++/libbpf ELF/BTF/map
preparation remains bootstrap work. Shared layouts are unchanged; complete
source-effect discovery and migration of all live users remain open.
