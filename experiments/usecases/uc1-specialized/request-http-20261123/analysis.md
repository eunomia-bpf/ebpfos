# Request-boundary selection on the frozen image

Question: can one real server choose a changed kernel implementation for selected requests on the retained image, and what does it cost?

Setup: kernel c6426300d8, unchanged isolation Native/AOT boots, 2,048 MiB and four vCPUs pinned to host CPUs 0–3. The kept nginx has four single-thread workers. Four Python clients maintain 32 persistent HTTP connections. An empty static identity request reports the serving worker PID through X-Worker. A userspace controller leases that worker for one data request, moves its actual thread through existing cgroup.threads into the selected threaded cgroup immediately before a selected request, and returns it to the base cgroup after the complete response. Other requests keep the base binding. The lease prevents simultaneous differently classified data requests on one event-loop thread. It also makes these application integration timings different from the existing wrk throughput cohort.

Selected files contain 4,096 nonzero patterned bytes; other files contain 8,192 different patterned bytes. All response bytes and worker identities are checked. Each phase uses the same four workers, five-second warmup and 30-second measured window: baseline, published generic operation control, published fixed-length operation version, rollback. The existing version-object substitutes argument 3 = 4096 into retained shmem_file_splice_read IR, followed by existing O2 and binder; its component section differs byte for byte from the generic control (both 1,352 bytes), and private text changes 4,184→4,168 bytes. No C/image/kernel/tool/application rebuild or runtime guard is involved. The already-approved map_create version remains globally published through the operation runs, including the actual AOT syscall holder.

| Observation | Native | AOT |
|---|---:|---:|
| Specialized selected HTTP median | 274.483 us | 287.277 us |
| Specialized selected full request median | 803.054 us | 836.801 us |
| Enter selected binding median | 56.350 us | 66.647 us |
| Leave selected binding median | 46.072 us | 59.683 us |
| Specialized selected full-request cost / baseline | 1.672 | 1.559 |
| Specialized other full-request cost / baseline | 0.902 | 0.953 |
| Specialized selected full-request cost / generic | 1.101 | 1.004 |

The full request timer starts before acquiring the serving-worker lease and includes both moves. HTTP timing excludes those moves. Move timing includes open/write/close; its actual cgroup write is recorded separately. results.csv has per-class rates, p50/p99 HTTP/full-request/queue/move timings; ratios.csv retains all phase comparisons. The timed arms record maximum host load 9.41, sampled cumulative vCPU wait 92.155–92.897 seconds and four endpoint meminfo snapshots (host.csv/memory.csv). These are sequential windows on a shared host; the lower HTTP-only medians are not attributed to specialization. The complete request measurement shows overhead rather than an end-to-end gain.

Official timing jobs 2112/2113 completed 994,872 measured data requests, zero byte mismatches. Four generic/specialized publications each linked and restored one operations table; the actual loaded-program tier is trusted (0 verified / 1 trusted each), irrespective of source metadata labels. Hardware observations are independent, untimed jobs 2117/2118: eight windows, selected hit in all four selected windows in an nginx task, no hit in four other-class windows, all completed without observer errors. All four selected entry register snapshots carry rcx=4096. The finite 32-request windows do not establish an unbounded absence property. Their per-request byte logs remain raw.

Earlier attempts remain: 2097/2098 lacked nginx's rewrite return module; 2099/2100 used the absent proc children interface; 2105/2106 passed retained loader options out of its required order. All were experiment-tool errors repaired through the existing APIs. Reader 2119 missed its math import; 2120 and final 2126 read the same completed data. No failed attempt was replaced or hidden. Every worker's CC/LD/AR-labelled build count is 0/0/0. Previews are direct --dry-run and shell syntax checks; make is not invoked by these jobs.

Limits: root orchestration, finite worker leases and fixed-size promises are explicit. The old io_uring request ABI stays absent in this configuration, while the measured route uses its existing threaded task binding. File-lifetime choices remain the separately published 40 snapshots/38 byte checks; this report adds real changed-body request selection. Host scheduling, client instrumentation and worker leasing prevent claiming a production throughput gain. No general static proof is inferred from trusted execution or hardware observations.

Conclusion: request-boundary selection, coexistence and rollback work on the kept image. The measured changed version has a full-request cost above its baseline and generic control in these windows.
