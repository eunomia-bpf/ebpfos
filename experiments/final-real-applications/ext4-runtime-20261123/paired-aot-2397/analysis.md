# AOT ext4 implementation: ten alternating compilation/service pairs

Question: what changes when the accepted upstream ext4 package replaces the
image implementation while a real build and services run?

Setup: job 2397, frozen c6426300d8 AOT image, retained 842-object package
from 2394/2395, 2048 MiB, four vCPUs pinned to host CPUs 0–3. Both arms keep
the same approved map_create holder. Each pair alternates image/upstream
order; ten pairs retain the original libbpf build, 5-second warmup,
30-second nginx/wrk and Pg/pgbench windows and million-request Redis runs.
Existing installed tools and the read-only userland data disk are used.
No kernel, image, Native, backend, JIT, verifier, loader or application is
rebuilt. Direct worker CC/LD/AR line counts are 0/0/0; make is not invoked.
Host-only reader 2409 exports the completed records, with the same zero
build counts. All pairs remain in the analysis.

| Metric | Image median | Upstream median | Median paired upstream/image ratio |
|---|---:|---:|---:|
| libbpf build seconds | 20.320723 | 20.143650 | 1.007918 |
| nginx requests/s | 42,576.755 | 38,397.985 | 0.904079 |
| nginx p99 ms | 14.475 | 19.255 | 1.391724 |
| Redis SET requests/s | 18,160.985 | 18,091.810 | 0.996952 |
| Redis SET p99 ms | 21.231 | 22.215 | 1.021874 |
| Redis GET requests/s | 41,989.460 | 40,514.770 | 0.964708 |
| Redis GET p99 ms | 4.859 | 5.291 | 1.084963 |
| PostgreSQL TPS | 2,186.166 | 2,134.626 | 0.964495 |
| PostgreSQL p99 ms | 42.5255 | 44.2075 | 1.031322 |

The ratio column is the median of ten within-pair ratios, not a ratio of
the two marginal medians. comparisons.csv retains each ratio's full range.
For example nginx throughput ratios span 0.450053–1.994165; p99 ratios
span 0.536947–7.074492. None is discarded.

All twenty guest launches, sixty service workers, twenty builds/ELF checks
and twenty pg_amcheck checks return zero. All eighty four-phase byte checks
return zero. Each of the ten upstream receipts loads 842 actual trusted
programs, zero normal-verified, publishes/restores 800 entries and 36
operation maps, with transaction/publication/restoration/pipeline errors
zero. The 42 entries without resident bindings retain the previously
reported package boundary; this run does not redefine the component's call surface.
Twenty captured kernel logs contain no BUG, Oops or OOM markers. Full
publication receipts and per-arm build, integrity, kernel and launch
records accompany the CSVs; full original guest archives stay on phobos.

Host contention differs by arm. Image/upstream median peak load1 is
7.69/7.17, with ranges 6.90–10.07 and 6.29–18.82. Median summed four-vCPU
run-queue wait is 51.884/52.733 seconds; maxima are 747.481/665.319 seconds.
Some full guest windows reach 375.690/355.774 seconds, so these waits are
not wall-time percentages. All observations remain in host.csv. Twenty
before-apps meminfo snapshots are retained; this cohort has no post-run
meminfo snapshot.

Conclusion: the complete upstream package publishes and rolls back cleanly
in all ten AOT pairs while the build, services and integrity checks complete.
The observed performance differences include substantial host contention
and do not establish an isolated implementation gain. This cohort records
no switch-pause observer; its phase timestamps include cold loading and
must not be called a switching pause. Separate existing HTTP/Redis response
gap and publication-syscall observations supply that next measurement.
