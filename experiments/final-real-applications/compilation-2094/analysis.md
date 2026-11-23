# Installed-toolchain compilation on the final image

Question: what is the end-to-end AOT cost of a real userland compilation?

Setup: kernel c6426300d8, the retained isolation Native/AOT images, four vCPUs pinned to host CPUs 0–3, 2,048 MiB guest. The extra read-only ext4 DATA disk contains installed GCC/make/Python and tracked userland libbpf sources plus their tools headers/build support. The unchanged initramfs boots first, then an overlay exposes this userland to a chroot. `make -j4` produces libbpf.so in the guest writable layer; readelf validates the ELF. Neither the kernel, boot images nor installed executables are built. This application compilation is the requested workload itself.

| Observation | Result |
|---|---:|
| Alternating pairs / successful builds | 10 / 20 |
| Native median wall seconds | 4.264377 |
| AOT median wall seconds | 4.400062 |
| Median paired AOT/Native wall ratio | 1.030368 |
| Paired ratio range | 0.917622–1.147454 |
| Output library bytes, every arm | 1,975,704 |
| Host one-minute maximum-load range | 6.53–8.30 |
| Sampled four-vCPU cumulative runqueue wait | 105.316–458.884 ms |
| Boot/workload endpoint meminfo snapshots | 40 |

Job 2094 is the official cohort, reader 2103. Pilots 2092/2093 only established functionality and are excluded. Initial data preparation 2090 failed on an outdated apt URL; 2091 succeeded after metadata refresh. All raw inputs/results/logs stay at the paths in jobs.csv and results.csv. The data volume subsequently gains missing Wine dependency files; the official cohort retains its own observations and is not attributed to that later volume state.

Limits: shared-host scheduling and warm file caches are part of these finite observations. No arms were excluded. The workload compiles one real library with four build workers, not an entire kernel or an autonomous coding-agent session. Kernel/host build commands are absent from this direct runner; command previews use --dry-run rather than make. Worker CC/LD/AR counts are 0/0/0; the guest compilation's own CC/link output is retained separately in each build.log.gz and is explicitly intended. Every arm's host load, CPU wait and actual MemTotal/MemAvailable/Slab are in results.csv and memory.csv.

Conclusion: the frozen AOT image completes the same userland compilation, with a 1.030 median paired wall-time cost in this cohort.
