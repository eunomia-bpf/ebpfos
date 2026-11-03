# Rung-2 network comparison

The current B pass was confirmed from TEST and its function-check-function-address receipt before snapshotting or running this cohort. Twelve guest boots completed: a two-image five-case preflight and five two-image six-case comparison pairs. All 70 workload rows return zero; all 41 stdout/stderr/console comparisons match. Every before/after clocksource readback is TSC. Preflight rows are preserved under phase=preflight and are excluded from the table.

| Workload | Native median [min,max] s | AOT median [min,max] s | Ratio of medians | Median paired ratio |
|---|---:|---:|---:|---:|
| busybox | 0.01 [0.00,0.08] | 0.02 [0.00,0.05] | short control | short control |
| virtio | 0.04 [0.00,0.26] | 0.05 [0.01,0.09] | short control | short control |
| network | 2.20 [2.15,2.30] | 2.31 [2.08,2.63] | sleep-containing control | sleep-containing control |
| http | 0.12 [0.03,0.49] | 0.14 [0.08,0.21] | short control | short control |
| http-bulk | 3.05 [1.35,4.19] | 2.69 [0.84,4.65] | 0.882x | 1.110x |
| http-small-batch | 1.87 [0.28,3.07] | 2.33 [1.51,2.63] | 1.246x | 0.857x |

The previously unsupported rung-1 HTTP case now succeeds on both matching network images. The B network control also verifies actual virtio-net driver traffic to the QEMU gateway, TCP HTTP and Unix-socket syslog. These are successful functional matches, not identical failures. This advances the conditional network-workload check without running the NUMS-owned measurement command or claiming a per-tier definition count.

The bulk HTTP workflow delivers and byte-compares eight 8-MiB response bodies (64 MiB total); the small batch does the same for 64 22-byte responses. They include daemon startup, client processes, compare work and cleanup-command cost. Loopback body transfer is not physical-NIC bandwidth, and cleanup command completion does not acknowledge detached server exit/reaping. Disposable-guest termination bounds all server processes. No service or host port is retained.

Scatter is large and both signs occur in paired ratios. Native bulk walls range1.35-4.19s and AOT0.84-4.65s; small-response native walls range0.28-3.07s and AOT1.51-2.63s. A ratio of medians below1 for bulk does not prove an AOT speedup, and the small-batch ratio does not establish a stable slowdown. These shared-hardware observations support successful workload equivalence and bounded performance evidence, not close-to-native networking as a general claim.

Single BusyBox/virtio/HTTP cases remain short and quantized at10ms. The B network case retains its two requested one-second waits, whose real completion time may vary; do not subtract exactly2s and call the remainder network or kernel cost. Detached httpd CPU is generally omitted from the child-rusage totals in http/http-bulk/http-small-batch, so those CPU columns are client/control accounting, not whole-server or whole-workflow CPU.

Native42/AOT45 are the independently passed matched B cohort with recorded shared drafts. They are separate from the rung-1 Native49/AOT51 performance images and must not be pooled to infer a compiler delta. Same-host boot identity and exact kernel versions are in setup.json. The passing B source inputs remain with RUNG2; only image/disk/payload copies under PERF are used here.

A subsequent operator-side SSH readback attempt lost its management-path DNS fallback. It ran no workload; the already completed guest rows and raw logs stayed intact. Readback resumed through the existing Windows OpenSSH/um760 route. No access keys, sessions or cluster configuration were changed, and no network failure was fabricated from that transport interruption.
