# Real compilation beside service tails

Question: does an application compilation complete under a scoped changed filemap_get_entry while nginx, PostgreSQL and Redis retain their results, and what tails are observed?

Setup: frozen isolation c6426300d8 Native/AOT, four vCPUs pinned to host 0–3, 2,048 MiB. The read-only ext4 DATA volume contains installed GCC/make/Python and tracked libbpf userland source; the guest builds libbpf.so with make -j4 in a chroot/overlay. The existing three service workers retain their five-second warmups, nginx/pgbench 30-second windows and one million requests for each Redis SET/GET. No image, kernel, toolchain or installed executable is rebuilt. The logic-version package is retained from the five-version case study; the root loader scopes it only to the compiler's cgroup, then restores it when the compilation finishes. Both controls and changed arms run on each image.

| Arm | Build seconds | nginx p99 ms | PostgreSQL p99 ms | Redis SET/GET p99 ms |
|---|---:|---:|---:|---:|
| Native control | 30.126207 | 26.06 | 94.010 | 30.191 / 17.999 |
| AOT control | 30.096983 | 29.36 | 105.462 | 30.079 / 17.935 |
| Native scoped logic | 30.284557 | 32.27 | 91.397 | 31.167 / 18.143 |
| AOT scoped logic | 30.411897 | 24.52 | 92.374 | 30.127 / 18.015 |

All four builds return 0, readelf returns 0, and each library is 1,975,704 bytes. Both scoped receipts link/restore one entry, actual trusted=1/verified=0. HTTP reports zero connection/read/write/timeout/status errors; all three application workers, sampled response/peer bytes, retained Redis value and PostgreSQL amcheck complete. Redis/PG metrics' empty errors dictionaries are not additional explicit error counters. Every build overlaps more than 30 seconds of each service client; overlap.csv gives actual uptime endpoints. Redis's fixed request count extends its run to 250–325 seconds and is not a longer measurement setting.

Host maximum one-minute load is 14.19 for controls and 14.57 for scoped arms. Four-vCPU sampled cumulative runqueue wait is 493.765–646.878 seconds across full observed windows. Eight endpoint meminfo rows preserve actual MemTotal/MemAvailable/Slab. This is one co-run per image/arm, not ten paired samples; no causal speedup or peer-isolation guarantee follows from the tails. The compiler cgroup receipt alone is not a body execution witness; separate focused real-compilation witnesses 2136/2137 are queued for that purpose.

Failures remain: 2101/2102 reused an input-recording path after prepare (host error, no guest); 2107/2108 completed their builds but workers shut down before controller integrity reads. Holding server teardown until after withdrawal fixes that lifecycle without changing client settings. Completed control guests 2114/2115 initially failed only in their host summary because it expected a midrun snapshot while the build hold wrote published/before-withdraw; readers 2127/2128 interpret their retained phases successfully. Reader 2123/2124's missing parser import is retained. Native control 2114 had a short diagnostic debugger/task enumeration; its raw observation is retained and the window includes that overhead. Every worker's CC/LD/AR-labelled build count is zero. Guest compilation CC/link logs are explicitly the application workload. Previews are direct tool --dry-run; make is not a host dependency.

Limits: this is a real compilation workload, not the autonomous agent building Linux, LLVM and npm repositories in the frozen story. The latter workload remains distinct. The five ordinary-verifier verdicts and standalone checker are separate evidence owned by the existing case report and VERIFY; this co-run changes neither.

Conclusion: the scoped logic version and the services finish this finite compilation cohort, with the actual tails and host conditions above.
