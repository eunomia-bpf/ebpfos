# Switch original fair-scheduler calculations under BusyBox

`--busybox-sched` adds `avg_vruntime` and `vruntime_eligible` to the preceding
three-entry process-setup group. Both original Linux bodies execute on actual
run queues in both versions. The average body updates live virtual-time fields;
the eligibility body retains its full signed128-bit comparison lowering.

Separate native/compiled four-vCPU KVM guests match256 exec results,256 file
cases,256 directory/symlink cases and eight BusyBox outputs. Eight held exec
calls span publication, eight partial updates reverse, and five final
registration inverses complete. All68 checks pass; a fresh preceding exec
regression passes61. [Analysis](sched-analysis.md), [checks](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/checks.csv),
[post-removal counts](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/final-counts.csv), [timings](../../../archive/experiments/rt-component-runtime/native-entry/sched-data/timings.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-sched \
  --out results/rt-busybox-sched-replay
python3 experiments/rt-component-runtime/native-entry/extract_setup.py --sched \
  --run results/rt-busybox-sched-replay \
  --regression results/rt-setup-filesystem-regression-20261014-02 \
  --out /tmp/rt-busybox-sched-tables
```

The retained image and compiler prerequisites are unchanged. A replay can use
`--source-group results/rt-busybox-sched-20261014-01/source.bc.gz` if the original
native units retire. The runtime policy remains compiled C; ELF/BTF/map
preparation remains C++/libbpf bootstrap work. Scheduler counters are checked
for conservation after synchronous removal, when no callback is still writing
them. Layout migration, full source-effect discovery and physical reclamation
remain open.
