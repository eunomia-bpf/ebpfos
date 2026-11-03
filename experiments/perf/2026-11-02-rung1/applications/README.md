# Larger rung-1 applications and batch cost attribution

Question: does the previously observed 2.583x/3.067x AOT/native BusyBox/virtio batch wall ratio persist, and which executable workload components consume its time? This is supporting M5 evidence on the existing EPYC 7R12 host, 16 visible CPUs and no PCID/INVPCID. It does not change a paper RQ or the six-number framework.

The frozen Native49/AOT51 images and read-only disk are reused from the parent experiment. Their recorded kernel identity is 2145f9d7f175faab45921609747a2d2a9bf5f246 plus shared drafts, not a clean source snapshot. No kernel, backend, image, runner or design document is changed. Four-vCPU/2048-MiB guests use the existing guest module and stable TSC path. Five fresh native/AOT pairs rotate arm order; the first real pair is retained as repetition 1 after complete output checks. Case order rotates by one within each subsequent pair and is identical for that pair's images.

`config.json` uses the existing name/argv workload-case format. `tools.eval.whole_image.image_workloads.workload_script` generates the script; `tools.kvm_guest.guest` runs it with `require_tsc=True`. Compare stdout using the existing `compare_output`, stderr and console by equality, and rc against zero. Low-level workload CSV output compares columns 0/1/2; its nanosecond column remains recorded separately.

BusyBox time writes `%e,%U,%S,%w,%c,%F,%R` to each separate NAME.metrics file: wall/user/system seconds, voluntary/involuntary context switches, major/minor faults. On failure, parse the final numeric CSV line and preserve any preceding diagnostic. The 10-ms displayed durations and CONFIG_HZ=250 sampled CPU accounting limit short-child attribution. Aggregate descendant CPU may exceed elapsed wall with parallel pipelines. Component controls overlap in functionality and are not additive; do not subtract their walls to manufacture a kernel-function cost.

The original 256-job cases are unchanged apart from the standard time format. Controls isolate external true, nested-shell startup, cat and sort pipelines, a 512-byte block read, the existing checksum operation, console writes and sysfs reads. The unchanged low_level_workload.c supplies syscall, page-fault and pinned context-switch controls. It is built in this Workspace with:

```sh
gcc -static -O2 -o /workspaces/perf-inputs/2026-11-02-rung1/applications/low-level runtime/measure/low_level_workload.c
```

Four application workloads use the same frozen 8-MiB ASCII corpus (65,536 lines, 4,096 distinct lines) and 128-file tree. Eight gzip round trips use cmp against original bytes; four tar/extract jobs use recursive diff; eight sort/uniq jobs compare a frozen independently Python-sorted oracle and validate unique/total counts; eight awk log scans compare an independently computed count/byte sum. setup.json records input sizes and expected values. Input files and the executable remain in /workspaces/perf-inputs/2026-11-02-rung1/applications. Guest tree extraction and initial disk seeding are outside the timed windows.

The parent README contains the direct guest invocation. For this config also stage its `files`, run its setup before /workloads.sh, and save /proc/stat and /proc/uptime after the set even on failure. Host child rusage, host elapsed duration, host load and boot-id are recorded for each whole guest invocation in host.csv. Those host spans include staging/boot/export/shutdown and cannot be substituted for individual workload walls. Guest stat snapshots bracket the complete set. Initial/default cgroup CPU state is read-only evidence, never changed.

The original old windows lack CPU-time or host per-task scheduling data; new measurements can test reproducibility and localize current workload cost but cannot retroactively identify every second in those historical windows. If large current excess remains after these comparisons, use existing kernel perf tooling in a separate instrumented diagnostic, retaining its overhead and scope. Never include profiled timings in the uninstrumented performance table.

Rung-2 B was still a queued_spin_lock_slowpath boot failure in the TEST record observed at entry. Reuse the parent's network case only after an actual B pass; a completed build/export or native-only network result does not meet that dependency. No measurement command is run by PERF. Raw receipts are under results/perf-2026-11-02-rung1/applications; compact CSVs and analysis are committed, and redundant logs are deleted after publication.
