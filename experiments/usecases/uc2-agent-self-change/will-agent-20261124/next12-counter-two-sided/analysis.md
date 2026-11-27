# Counter two-sided threshold: completed original cohort1921

Question: does the changed percpu_counter_add_batch version reduce the real
libbpf build task time in the existing cgroup-scoped build loop?

Setup: frozen c6426300d8 kernel and Native image; unchanged existing producer,
2GiB/4vCPU guest, tools/lib/bpf/libbpf.so make-j4 beside nginx, Redis and
PostgreSQL. Existing ordinary admission1902 verifies; item19 remains open38,
not a completed provenance proof. Candidate entry/full diagnostic1908 is
retained separately. This is the original single five-pair cohort, not a rerun.

| Pair | Control s | Candidate s | V-C s | nginx p99 C/V ms | PG p99 C/V ms |
|---|---:|---:|---:|---|---|
| 0 | 156.472772183 | 132.789791976 | -23.682980207 | 1380.0/1280.0 | 3751.487/4552.245 |
| 1 | 107.600563657 | 136.163368217 | +28.562804560 | 1470.0/1210.0 | 3559.651/4047.348 |
| 2 | 133.839067291 | 124.622204776 | -9.216862515 | 1030.0/1240.0 | 2640.709/3839.851 |
| 3 | 67.071495032 | 105.545434918 | +38.473939886 | 1150.0/1250.0 | 1452.921/2256.591 |
| 4 | 49.042728225 | 48.865835870 | -0.176892355 | 573.93/385.0 | 1078.786/873.965 |

Result: median paired difference -0.176892355s,3/5 faster. All10 arms'16
return codes, build/ELF/validation and integrity checks pass. All5 candidate
arms load verified1/trusted0 and publish/restore1/1 with zero errors.
nginx timeouts128/144 are retained; they are not an extra selection gate.
All per-arm service p99s, load1 and vCPU run-queue waits are in result.json
and the immutable windows/progress snapshots. The last arm has load16.18,
run-queue wait3331112.926353ms, nginx p99385ms and PG p99873.965ms.

Conclusion: keep by case2-keep-rule.json. Five build proposals now qualify;
the earliest qualifying cohort1623 and25777.788270558s to first kept gain
remain unchanged. This modest one-cohort result is not a causal performance
proof, significance claim or persistent installation: every arm restored
its binding. Source/site/shared-layout obligations remain as reported.
Raw: /workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261126-counter-two-sided-libbpf-five-pairs.
