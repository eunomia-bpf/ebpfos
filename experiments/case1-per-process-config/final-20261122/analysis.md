# Case study1 on restored isolation

Question: do the existing per-process/cgroup configuration arms preserve the machine value for peers, and what throughput does the init_on_alloc arm produce?

Jobs1910–1921 use c6426300d8 Native/AOT from the restored04 set. Config arms reuse the retained cap_mmap_addr component and userspace binary, seven boots each. Throughput arms reuse PostgreSQL and the retained specialized sk_alloc component, three boots per image/arm,10s warmup/30s measurement,6144MiB guest. Reader1978 only reads completed outputs. All12 producer workers and the reader have CC/LD/AR0/0/0; no image, tool, Native or kernel compile.

|Image|Arm|Boots|Peer maps page0|Selected maps page0|Actual published load tier|
|---|---|---:|---:|---:|---|
|Native|machine-off|7|0/7|0/7|original|
|Native|machine-on|7|7/7|7/7|original|
|Native|process-on|7|0/7|7/7|trusted|
|Native|process-on-cgroup|7|0/7|7/7|trusted|
|AOT|machine-off|7|0/7|0/7|original|
|AOT|machine-on|7|7/7|7/7|original|
|AOT|process-on|7|0/7|7/7|trusted|
|AOT|process-on-cgroup|7|0/7|7/7|trusted|

All28 scoped publication receipts link and restore1 entry, with0 publication/restoration errors and loaded_programs verified0/trusted1. The historical per-function ledger says verified; the actual root load skips its proof, so this run establishes trusted execution and the observed scope selection. [results.csv](results.csv) preserves every boot; [jobs.csv](jobs.csv) separates process rc from application outcomes.

The unbound PostgreSQL machine arms each complete3 full30s windows: median1417.976713tps Native and1521.628549tps AOT. All6 bound arms have no measured window or publication receipt. Their server log records `ldimm64 failed to find the address for kernel symbol '.str.2.9084'.` while loading retained sk_alloc; Native also returns image-link ENOENT. Blank throughput stays unknown and produces no paired bound/unbound cost. [throughput.csv](throughput.csv) preserves all12 attempts and their import diagnostics. Successful job exit is not successful application startup.

The current throughput.config root is sk_alloc, folding init_on_alloc on the socket allocation path. The earlier report's page-cache/post_alloc_hook interpretation does not describe this saved configuration. This run cannot attribute a throughput effect to zeroing every PostgreSQL page. Wine and the debugging arm remain distinct unexecuted applications on this final image.

Follow-up:1980 regenerated only the required specialized sk_alloc component from this frozen image's linked IR using the existing producer. Native2023 and readiness-corrected AOT2030 now complete all six bound windows with actual trusted publication/restoration; [the current-component report](../final-current-20261123/analysis.md) preserves every rate and the startup repair. These failed raw attempts remain retained. Scope-selection success here covers the finite mapping workload; general isolation, knob effectiveness on every allocation and complete application equivalence remain separate properties.
