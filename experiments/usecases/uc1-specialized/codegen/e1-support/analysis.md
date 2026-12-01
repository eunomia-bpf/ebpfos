# E1: stock-to-support-native overhead

## Question

What does the project's support-native build cost against stock Linux, before adding AOT body execution? This is E1's stock-to-native component. The complete three-kernel E1, the five same-input frame boot pairs and E2 whole-chain specialization remain pending.

## Setup

Reuse the immutable kernels built for E4: stock unmodified v7.1.8 O2/full LTO and the support-native build with EBPFOS/PTVIEW. Same ordinary options, Clang/LLD18, four vCPUs, two GiB, host CPU, pti=off, TSC, explicit tmpfs at /tmp and identical frozen executables. The configuration delta is ../../e4-policy/kernel-config.diff. Support additionally uses the normal source-declarations/native-section producer flags retained in /workspaces/uc1-inputs/e4-policy/support/native-kcflags.txt; stock does not use that producer. Thus the comparison attributes the combined support build, not CONFIG_EBPFOS alone or an individual implementation.

Both configurations are five-level-capable. Live QEMU register readouts in main/paging-observation.txt and paging-observation-stock.txt show CR4=0x3506b0, with LA57 clear: both execute four-level paging. These were host-side metadata observations without a guest pause. Guest commands, actual image digests, versions, before/after TSC readbacks and raw workload outputs are retained under results/uc1-specialized/codegen/e1-support/main.

Five alternating boot pairs rotate case order. The existing low-level-e1 binary measures raw getpid including its userspace loop; raw fork from parent pre-fork to child after first getpid, including scheduling and clock reads; and one-million hot 64-byte pread/pwrite or pathname newfstatat operations with its existing checks. The getpid case uses its existing single-vCPU affinity. BusyBox process pipelines and lmbench fork/exec retain their original timing windows. Do not compare the fork-to-first-getpid metric directly with lmbench fork-plus-exit latency.

Preflight1 failed only the retained virtio-console workflow: /dev/hvc0 is absent in these minimal kernels. Its eight process/file controls returned0, but the entire prefix is excluded from reported timing. Remove this unavailable device workflow from both E1 arms without changing its assertion, rebuilding kernels or changing remaining probes. Preflight2 runs the complete corrected matrix once and compares all outputs. The unchanged frame workload retains its own virtio control. Main results exclude both preflights.

## Results

All ten main boot controllers and all eighty workload executions returned0. Forty per-cycle workload output comparisons matched. Every boot retained TSC before/after. No compiler, verifier or kernel runtime check was added. results.csv retains each per-boot metric, summary.csv group statistics, and paired.csv the median of the five support/stock ratios. The low-level value in each boot is the mean over its fixed operation count; the table takes the median across those boot values.

| Workload / primary metric | Stock median | Support-native median | Paired support/stock median [min,max] | Support slower pairs |
|---|---:|---:|---:|---:|
| Raw getpid, ns/op |54.313|52.806|0.9680 [0.9624,0.9979]|0/5|
| Raw fork through first getpid, us/op |278.633|288.809|1.0689 [0.7629,2.3760]|3/5|
| Hot pread, ns/op |149.782|155.918|1.0184 [0.7852,1.1067]|4/5|
| Hot pwrite, ns/op |166.569|165.830|0.9974 [0.9175,1.0214]|2/5|
| Hot pathname newfstatat, ns/op |323.888|294.516|0.9121 [0.6389,0.9821]|0/5|
| BusyBox batch, wall s |1.050|1.570|1.0977 [0.8925,1.8571]|4/5|
| lmbench fork+exit, us/op |464.558|329.936|1.2683 [0.2112,3.5307]|3/5|
| lmbench exec, us/op |865.316|895.745|1.1190 [0.7125,1.3301]|3/5|

Group medians are not the paired ratios denominator/numerator: for example, lmbench fork has a lower support group median while its median paired ratio exceeds1. Both facts follow from the same five rotated pairs. Do not replace the paired result with a ratio of group medians. BusyBox system-time paired median is1.2424 [0.7500,3.1750]. The CSVs retain application user/system/wall values separately. Lmbench adaptively calibrates its work count, so its total process wall time is diagnostic, not the per-operation performance metric.

The native support build is slightly faster in every getpid/stat pair here, while fork, read, process pipelines and lmbench have mixed signs or substantial spread. This is not a consistent large startup penalty, a demonstrated support-code speedup, or an attribution of the earlier native/AOT gap. It is a measured combined-build control on a shared host.

## Limits and conclusion

This shared host is noisy. The export overlapped the first portion of this matrix, and other workstreams were active; changing host contention prevents a precise causal overhead estimate. Per-boot ratios and their range describe the observation; small gaps are not final quiet-host magnitudes. Byte/identity/child-status oracles belong to the unchanged workloads, not the support implementation. A positive gap is an observed combined-build difference, not an isolated causal cost or an explanation of AOT cost. No AOT body, scoped policy or specialization is attached in these controls. Consequently this result cannot establish that per-process specialization beats stock. E4 supplies separate, verified scoped-policy evidence; it is not combined numerically with this cohort. The next decisive measurements remain the matched AOT arm and the same-input frame ablation, followed by E2 automatic whole-chain specialization.

The common frame export's batch003 again exceeded its existing1200s guest timeout. A live inspection found active loads at sha256_blocks_generic and later crc32_be, with guest PCs in verifier-state cleanup, allocation and symbol lookup. It establishes admission/export work as a setup bottleneck, not a cause of workload runtime. The earlier three completed batches remain usable. Remaining wall time cannot be estimated reliably from the stalled batch; use the existing census export's smaller uniform batches on the unchanged common BPF inputs next, retaining the same kernel, automatic normal/trusted path and timeout. Do not replace missing exports with native fallback or report an incomplete image as whole AOT.

## Current compiled-image replay, 2026-11-09

Job 154 ran the six available retained E1 workloads on matching Native and compiled images from the persistent minimal kernel build. The runtime has no policy attached. The producer was job 144 at 9414de8648, kernel 5ee00a44562907f39c3c8594e86da13a26bca78f; the workload runner was main a3a59cd333. Image counts are 6345 verified, 68430 trusted and 468 native, with 74579 replaced sections. The joined export retains seven concrete per-object failures and no empty reasons (full receipt in current-receipt.json); those functions stay native. Serialized jobs 153 and 154 used the same locked tree without an intervening image build. The immutable counts and export receipt copied by job 153 identify the cohort, rather than the tree's later state.

Five alternating boot pairs produced 30 matching workload outputs and 60 nonempty timings in 38.497 seconds of function-check time. Existing workload result/identity checks were unchanged. BusyBox wall/user/system measurements retain their 0.01-second source resolution; conversion to nanoseconds does not increase precision. The extractor retains zero-clock samples, reports ratios with a zero Native denominator as undefined, and counts those cells explicitly; paired faster/slower counts still compare the original values. BusyBox system time has two such undefined pairs and three defined ratios (median 3.0); its group medians are 0.02 s Native and 0.06 s compiled. The five low-level cases use their existing elapsed nanosecond clock and operation counts.

| Workload / primary metric | Paired compiled/Native median | Range | Compiled slower pairs |
|---|---:|---:|---:|
| busybox-batch256 / wall | 1.6471 | [0.9259, 2.0588] | 4/5 |
| file-read / latency | 1.1822 | [1.1045, 1.1874] | 5/5 |
| file-stat / latency | 1.1378 | [1.0589, 1.1397] | 5/5 |
| file-write / latency | 1.1237 | [1.0115, 1.2742] | 5/5 |
| fork-syscall-cost / latency | 2.1081 | [1.3712, 2.8187] | 5/5 |
| syscall-cost / latency | 1.0607 | [0.9397, 1.2114] | 4/5 |

current-results.csv contains all 80 metric samples; current-summary.csv contains group statistics; current-paired.csv contains paired ratios and undefined-pair counts. Job 157 extracted these tables from the retained job 154 raw data, after the zero-denominator repair in 2ba06ff5bb. The exact workload configuration is experiments/aot/liveaot/current-rungs/phobos.json (performance). Raw data is /workspaces/store/trees/edit-loop-native/raw/e1-current-timed-20261109/aot/performance.

This replay establishes the current Native/compiled performance baseline, with shared-host spread. It does not rerun the historical stock/support-native comparison above: those two control images and the two lmbench binaries are unavailable here. It does not isolate support-feature overhead, identify which tier ran each workload path, or establish a specialization speedup. The historical CSVs remain the original stock/support cohort.
