# Application comparison and current cost attribution

This record retains distinct timing cohorts and diagnostic follow-ups. The latest OpenSSL/Git/bzip2 extension and matched cpu-clock sampling are below; results from different cohorts are not pooled.

All ten guest archives completed between 2026-11-02 19:11:28 and 19:16:03 UTC, before the coordinator-declared 19:17-23:57 Workspace pause. The pause creates no guest failures in this cohort. All 170 case rows have rc=0; all 90 comparisons (17 cases plus console per pair) pass. Every complete set retains TSC before/after. Guest archive times, compact outputs and recorded host rusage/load are the execution evidence.

| Case | Native wall median [min,max] s | AOT wall median [min,max] s | Ratio of medians | Median paired ratio | Native user/system median s | AOT user/system median s |
|---|---:|---:|---:|---:|---:|---:|
| busybox-batch256 | 0.89 [0.79,1.04] | 0.99 [0.91,1.26] | 1.112x | 1.112x | 0.95/0.26 | 1.05/0.30 |
| virtio-batch256 | 1.30 [1.23,1.47] | 1.47 [1.45,1.74] | 1.131x | 1.169x | 1.22/0.25 | 1.31/0.44 |
| external-true | 0.28 [0.23,0.55] | 0.38 [0.26,0.75] | 1.357x | 1.261x | 0.18/0.11 | 0.20/0.21 |
| nested-shell | 0.29 [0.24,0.85] | 0.41 [0.26,0.62] | 1.414x | 1.083x | 0.19/0.11 | 0.22/0.19 |
| cat-pipeline | 0.58 [0.49,0.63] | 0.65 [0.57,0.83] | 1.121x | 1.143x | 0.50/0.15 | 0.56/0.19 |
| sort-pipeline | 0.54 [0.48,0.67] | 0.70 [0.58,0.79] | 1.296x | 1.204x | 0.63/0.14 | 0.72/0.24 |
| block-read | 0.37 [0.30,0.42] | 0.44 [0.35,0.65] | 1.189x | 1.190x | 0.20/0.13 | 0.23/0.21 |
| block-checksum | 0.58 [0.49,0.65] | 0.64 [0.62,0.71] | 1.103x | 1.148x | 0.62/0.14 | 0.70/0.20 |
| console-write | 0.32 [0.29,0.76] | 0.42 [0.34,0.54] | 1.312x | 1.077x | 0.20/0.12 | 0.23/0.22 |
| sysfs-read | 0.24 [0.23,0.46] | 0.27 [0.25,0.46] | 1.125x | 1.087x | 0.19/0.07 | 0.20/0.09 |
| syscall-cost | 0.06 [0.05,0.16] | 0.07 [0.06,0.07] | 1.167x | 1.167x | 0.02/0.04 | 0.02/0.04 |
| page-fault | 0.02 [0.00,0.07] | 0.02 [0.00,0.02] | 1.000x | unresolved | 0.00/0.02 | 0.00/0.01 |
| context-switch | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] | unresolved | unresolved | 0.00/0.00 | 0.00/0.00 |
| gzip-roundtrip | 2.11 [1.50,2.58] | 1.84 [1.66,2.69] | 0.872x | 0.976x | 1.30/0.73 | 1.25/0.58 |
| archive-tree | 0.71 [0.37,0.87] | 0.75 [0.44,0.90] | 1.056x | 0.981x | 0.06/0.65 | 0.06/0.66 |
| sort-uniq | 3.29 [2.99,4.08] | 3.10 [2.45,4.12] | 0.942x | 0.993x | 1.32/2.12 | 1.23/1.87 |
| log-query | 0.61 [0.60,0.91] | 0.65 [0.61,0.75] | 1.066x | 1.016x | 0.56/0.06 | 0.58/0.06 |

The four larger applications all match independent byte/count oracles. Gzip/sort ratios of medians below 1 do not establish an AOT speedup: their median paired ratios are 0.976x/0.993x, and their per-boot ranges overlap strongly. Application windows process eight full 8-MiB gzip/sort/query jobs or four full tree archive/extract jobs, including their result checks.

## What the original slowdown means now

The identical original 256-job batches now have medians 0.89/0.99 s (BusyBox native/AOT) and 1.30/1.47 s (virtio native/AOT), versus 3.00/7.75 s and 3.12/9.57 s in the parent run. Their current AOT/native ratios are 1.112x and 1.131x; the historical 2.583x/3.067x ratios are not reproduced. The frozen images and disk are unchanged, and the host boot-id remains the same. The original load observation was 45.79/41.13/35.19; current per-boot load is recorded in host.csv. This supports substantial execution-environment sensitivity, not a fixed threefold cost of AOT compilation.

Both historical and current refined TSC frequencies are approximately 2199.95 MHz. Their clocksource readbacks are stable TSC, so no threefold frequency/calibration discrepancy is observed. Current cgroup cpu.max is max 100000, nr_throttled=0 and throttled_usec=0; this run has no observed cgroup CPU quota throttling. Those current readings do not reconstruct historical host scheduling.

The component controls locate current costs in process-heavy work: 256 external true jobs cost 0.28/0.38 s, nested shells 0.29/0.41 s, cat pipelines 0.58/0.65 s and sort pipelines 0.54/0.70 s. The original BusyBox job contains a nested shell and both pipeline patterns; virtio additionally includes a small block read, checksum pipeline, console write and sysfs read. These controls share work and run with different concurrency, so their durations must not be added to reconstruct the original job.

For the serial nested-shell control, the displayed median user/system times are 0.19/0.11 s native and 0.22/0.19 s AOT, approximately its 0.29/0.41 s wall. Thus its current excess is predominantly accounted execution time, with a larger system component, rather than a large unaccounted wall-only wait in guest accounting. With no reliable paravirtual steal accounting, guest CPU charging can include host descheduling and does not independently rule out host wait. The full BusyBox user/system medians are 0.95/0.26 s native and 1.05/0.30 s AOT; virtio is 1.22/0.25 s versus 1.31/0.44 s. These are independently computed sampled medians, not additive elapsed-time partitions.

The bare syscall and pinned context-switch controls do not by themselves reproduce a threefold penalty. Short displayed CPU/wall readings are quantized; the low-level workload also retains its own nanosecond window for analysis. High minor-fault counts in process-heavy controls reflect repeated executable address spaces, not equivalent counts of uniquely touched source functions. No coverage claim follows.

Historical per-task CPU time, runnable delay and host steal were not captured. Therefore the historical excess cannot be fully assigned to scheduling or a specific kernel function. Shared-host contention is consistent with the load change and the non-reproduction, but remains an inference. The separate diagnostics below locate native process-management paths and test current counted execution cost; their instrumented results stay separate from this table.

## Limits and next dependency

The source cohort includes shared drafts, and the current shared guest-helper revision differs from the historical execution environment. Raw command receipts preserve actual QEMU arguments. Case order and arm order are controlled within each pair, but the experiment is not a dedicated-machine performance claim. Aggregate child CPU can exceed elapsed wall for parallel pipelines; CONFIG_HZ=250 and BusyBox 10-ms displays limit small-child accounting. Guest /proc/stat lacks a reliable paravirtual steal breakdown in this configuration. Host rusage spans complete guest invocations, including boot/export, and is not substituted for workload CPU.

Rung-2 B is checked from its owning TEST/RUNG2 records, not inferred from a completed export or native network boot. Network reuse remains pending a real B pass. PERF does not run the NUMS measurement command or change shared runner/kernel/design paths.

## Independent diagnostics after the pause

The upstream perf CLI was built statically from the existing kernel tools, with the documented static link option and NO_LIBPYTHON=1/NO_JEVENTS=1 because this Workspace lacks python3-config. It reports 7.1.8.gaf64aef8427a. No target kernel or image was rebuilt. The initial interrupted build window is not an experiment failure; the fresh post-resume tool build succeeded. About 28 MB of abandoned feature objects and 109 MB of completed build objects were removed after checking that no active job read them; the CLI and active/passing input files remain.

`perf record -e cpu-clock` could not start either target workload: the frozen kernels have CONFIG_EVENTFD=n and the recorder returns 255 at wakeup eventfd creation. The existing tracefs/kprobe facility works on native, but AOT rejects the very first `p:perf_clone_in kernel_clone` registration with EINVAL. A `sh -x` check identifies that exact write, and both live kallsyms exports contain kernel_clone. These are real instrumentation limitations after the pause, not workload mismatches, guest timeouts or reasons to modify the passing images. `diagnostic-attempts.csv` preserves failures separately from executed payloads.

Native trace uses mono timestamps and paired entry/return probes on kernel_clone, do_execveat_common and load_elf_binary. All four traces have zero dropped/overrun events, zero unmatched pairs, and no missing kretprobe instances. The resulting spans are elapsed intervals, include observer/scheduling effects, and are not CPU-time partitions. ELF spans are nested inside exec; sums across categories must not be added. The two initial clone/exec/ELF operations include perf startup. kprobe_profile also counts collector commands after tracing is disabled, so its totals are not the paired-trace window; its missed-instance columns are all zero.

| Native case | clone calls, median us | exec calls, median us | ELF calls, median us |
|---|---:|---:|---:|
| BusyBox batch256 | 1282, 89 | 1026, 72 | 1026, 51 |
| virtio batch256 | 1282, 90 | 1538, 73 | 1538, 52 |
| nested-shell256 | 258, 163 | 258, 67 | 258, 47 |
| archive-tree4 | 22, 109 | 22, 108 | 22, 66 |

This localizes substantial microbenchmark work to repeated process creation and executable loading, rather than sorting three numbers or reading 512 bytes alone. The BusyBox trace accumulates 130.667 ms in clone and 82.323 ms in exec (including 58.289 ms in ELF); virtio accumulates 120.898 ms in clone and 120.295 ms in exec (including 86.116 ms in ELF). Those sums are measured native elapsed spans in a separate diagnostic, not percentages of the five-run CPU/wall medians and not AOT function costs.

Software-only perf stat executes the same four workloads on both images, in reversed image order relative to the hardware-counter diagnostic. All payload return codes and compared outputs pass. Its single-pair task-clock readings are:

| Case | Native accounted task-clock ms | AOT accounted task-clock ms |
|---|---:|---:|
| BusyBox batch256 | 1308.49 | 1532.46 |
| virtio batch256 | 1353.24 | 1553.44 |
| nested-shell256 | 292.68 | 438.08 |
| archive-tree4 | 824.87 | 949.46 |

These corroborate a current modest batch excess and a process-start cost, not a fixed threefold batch penalty. They are aggregate accounted guest CPU, not physical CPU service with host waiting subtracted. They have one pair and do not replace the five-pair performance table.

The additional virtual PMU diagnostic reports nearly identical retired user instructions across images (BusyBox 279218884/279218998; virtio 425571780/425572655), while counted kernel instructions are 1312030565/3031475992 and 1761637938/3846076011. All counters report 100% running. This is evidence of more kernel instructions in that instrumented execution, not an uninstrumented code-size or function-body instruction count: perf's inherited counter bookkeeping is also kernel work. Its task-clock rises to 20.107/20.711 s and 28.807/29.670 s, far above both software-only diagnostics and clean runs. The observer materially changes the workload. No PMU-derived slowdown is promoted to an application result.

The supported explanation is therefore bounded: the tiny historical batches amplify process/exec/fault and kernel work; current AOT shows a modest excess in these batch group medians with startup controls and kernel-accounted work contributing. The historical 2.6-3.1x wall ratio is strongly environment-sensitive and is not reproduced. Its exact host wait contribution remains unknown because the necessary historical scheduling observations were never collected. Present instruction counts or native-only traces cannot retroactively fill that gap. A matched AOT function-latency profile needs an instrumentation path accepted by that passing image, while the conditional network run still needs rung-2 B.

## OpenSSL, Git and bzip2 application extension

Five further native/AOT pairs reuse the same frozen images, four-vCPU/2048-MiB guest defaults, stable TSC and 8-MiB corpus. OpenSSL and Git are the existing packaged Workspace executables with snapshotted dynamic libraries and loader, staged identically into both guests; versions/dependencies are in extended-setup.json. Git uses diff --no-index and creates no repository, branch or checkout. All 50 workload rows return zero and all 30 pair/console comparisons match. Each Git invocation correctly returns 1 for differences; its eight raw rc values per boot are preserved separately and are not treated as command errors.

| Case | Native median [min,max] s | AOT median [min,max] s | Ratio of medians | Median paired ratio |
|---|---:|---:|---:|---:|
| busybox-batch256 | 0.92 [0.77,1.06] | 1.14 [0.96,1.22] | 1.239x | 1.196x |
| virtio-batch256 | 1.40 [1.29,8.12] | 1.63 [1.46,1.77] | 1.164x | 1.043x |
| openssl-file-cycle | 3.67 [3.18,3.78] | 3.38 [3.35,4.21] | 0.921x | 1.063x |
| git-no-index-diff | 1.52 [1.07,1.58] | 1.41 [1.11,1.63] | 0.928x | 0.974x |
| bzip2-roundtrip | 11.79 [10.67,12.34] | 11.58 [11.05,13.25] | 0.982x | 1.018x |

The OpenSSL window comprises 32 AES-256-CTR encrypt/decrypt file cycles. The key/IV are public fixed benchmark vectors. Every ciphertext is compared with a separately produced host reference, and every plaintext with the original. Git runs eight numstat comparisons of the original corpus and a version with 9376 changed lines; the one-row change counts are checked. bzip2 runs four complete compression/decompression/cmp cycles. These are actual application commands on synthetic inputs, not full application-server or production-workload claims. Paired ratios and spreads preclude claiming an OpenSSL/Git speedup from the ratio of medians alone.

The 8.12-s native virtio sample is retained, including its 7.11-s guest system charge. It demonstrates a large outlier in native itself; it is not an AOT regression. Host marker observations do not precisely delimit this sample: one observed whole-set interval is 18.515 s while its guest case walls sum to 25.42 s. The full command-to-output host artifact span is 35.259 s, including boot/export. This is boundary latency/contamination, not a basis for declaring either seven seconds of host wait or a broken guest clock.

The existing on_serial hook passively reads QEMU descendant thread scheduler-runtime counters when set-level markers are observed. extended-observations.json retains actual timestamps, previous callback timestamps and thread identities; extended-host-runtime.csv reports only common-thread deltas. The first pair lacks end observations due to an observer chunk-retention defect; subsequent end observations can also be absent when process completion precedes the next callback; primary workload results are unaffected and neither missing interval is imputed. Only 5 complete observed intervals were retained; missing ends are 00-native, 00-aot, 02-aot, 04-native, 04-aot. Missing data are not imputed. Changing thread sets are recorded. A 0.5-s poll sleep is not a latency bound, callbacks only run on new bytes, and observation gaps can be long. These intervals are not exact workload/CPU partitions and are not used to attribute historical waiting. Host sched_schedstats remains 0; runnable delay stays unavailable, never zero-by-assumption.

The optional observer does not identify vCPU threads: captured comm values do not match its CPU-name selector. The former computed zero in common_vcpu_seconds was an empty-selection artifact and is now unavailable. Common-thread runtime is retained; neither vCPU service nor runnable wait is claimed. No clean application run is repeated or discarded for observer misses.

## Matched cpu-clock sampling on both passing images

The earlier eventfd recorder limitation is now resolved in the diagnostic tool, without changing either kernel. Upstream builtin-record.c already guards wakeup eventfd with HAVE_EVENTFD_SUPPORT; Makefile.config derives it from feature-eventfd. The top wrapper does not propagate the hyphenated feature override, so its first candidate still produced feature-eventfd=1 and was not used for sampling. The documented direct Makefile.perf entry produces feature-eventfd=0. The same static CLI then records and reports the exact same workloads on native and AOT. No source patch, new runner or kernel feature is added.

Three fresh profiling pairs alternate image order and rotate case order within a pair. The first pair had only 45 nested-shell samples, motivating two more unchanged profiling pairs rather than changing frequency. All 24 record/report cases return zero; all 12 native/AOT payload comparisons and three console comparisons match, and every report says zero lost samples. The kernel lacks /proc/schedstat, so its warning is retained and no scheduling-delay analysis is inferred. sampled-results.csv preserves totals; sampled-self.csv preserves all 1353 report rows, including repeated locations across runs, with exact sample and nominal-period counts.

These are self-sample shares of collected nominal periods, not percentages of slowdown, latency, physical CPU time or compiled-function coverage. Nominal event-count/period sums are not converted into elapsed CPU time. Default cpu-clock sampling and short-lived processes produce modest sample totals and sampling bias; zero ring-buffer loss does not mean every task or short function was sampled. Ranges below are across three profiling boots, not confidence intervals.

| Workload | Reported location | Native median [min,max] self share % | AOT median [min,max] self share % |
|---|---|---:|---:|
| busybox-batch256 | kernel_init_pages / AOT namespaced location | 15.24 [13.51,29.58] | 14.89 [4.95,24.36] |
| busybox-batch256 | _raw_spin_unlock_irqrestore | 9.46 [8.33,14.60] | 10.00 [5.53,14.36] |
| busybox-batch256 | handle_mm_fault | 0.32 [0.00,0.68] | 3.08 [2.97,12.77] |
| virtio-batch256 | kernel_init_pages / AOT namespaced location | 10.65 [4.56,22.17] | 8.46 [2.30,13.48] |
| virtio-batch256 | _raw_spin_unlock_irqrestore | 13.31 [9.88,20.25] | 14.10 [9.97,26.06] |
| virtio-batch256 | handle_mm_fault | 1.27 [0.72,1.90] | 5.39 [4.61,6.41] |
| nested-shell | kernel_init_pages / AOT namespaced location | 27.27 [20.00,37.86] | 27.94 [19.23,35.71] |
| archive-tree | memcpy_orig / AOT copy_folio location | 80.60 [47.83,81.77] | 81.63 [74.22,83.19] |

The literal AOT page-init label is .__bpf_native_kernel_init_pages_0_1; the archive copy label is .__bpf_native_copy_folio_from_iter_atomic_8_1. The labels are preserved exactly in the CSV. Their names alone do not classify verified/trusted/native tiers, prove a one-to-one source function boundary, or measure a native-relative function speed. Allocation/new_slab, page faults and MM handling also appear in the raw reports. IRQ-restore samples can reflect deferred timer delivery when interrupts become enabled; they do not quantify spinlock cost or lock waiting.

A separate -g pair records the two original batches with callchains. All four payloads and paired console bytes match, all cases return zero and reports have zero lost samples. For BusyBox, native has 78 chains containing page initialization: all show allocation, 54 also contain clone/address-space-copy anchors and 24 fault anchors. AOT has 68 such chains: all show allocation, 49 clone/copy anchors and 19 fault anchors. The virtio counts are retained in callchain-results.csv. This directly associates observed page-init work with process memory setup and faults, consistent with the earlier native trace of roughly five clones and four/six exec operations per tiny job.

These are symbol co-occurrences in sampled stacks, not dynamic call counts or an exhaustive ordered call graph. Clone anchors mean any of kernel_clone/copy_process/copy_mm/copy_page_range; fault anchors mean handle_mm_fault/do_user_addr_fault. Kernel label repetition is retained (12/3 native chains, 37/31 AOT chains for BusyBox/virtio), and user labels are often unknown because the packaged BusyBox is stripped. Thus no complete unwinder-fidelity claim, elapsed-time partition or per-function regression ratio is derived. Compressed perf data, full reports and stacks are retained separately from clean application timings.

The new evidence improves the explanation from only process counts to concrete current CPU paths: page allocation/initialization during cloning and faults, allocator/MM work and copying dominate relevant sampled locations; large archive jobs move substantial payload data, while tiny batches repeatedly pay process-memory setup. Current AOT self-samples expose more fault/MM/slowpath activity in some profiles, but percentages and short, instrumented runs do not causally apportion the historical wall gap. The old 2.6-3.1x value remains unreproduced as a fixed AOT penalty, a large native outlier occurs in the new matrix, and exact historical host waiting remains unknown. No candidate flag or passing kernel is changed to make results look faster.

## Network dependency resolved

The updated TEST authority reports rung-2 B passed at2026-11-03 01:15UTC for Native42/AOT45. Its receipt moved to function-check-function-address; the original function-check/B-status.json is a historical failure, not the current gate. The separate [network follow-up](../../2026-11-03-rung2/analysis.md) now reuses the original cases and preserves its own images, source identity and timings. Earlier pending observations in this file are retained as history.
