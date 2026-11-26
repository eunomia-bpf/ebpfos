# Sync readahead timing cohort1793

Question: does the admitted page_cache_sync_ra version reduce libbpf build time?
Setup: frozen c642 kernel/Native image,2048MiB4vCPU, original libbpfmake-j4
and nginx/Redis/PostgreSQL commands, five alternating pairs, single publisher
and matching build cgroups. Package1736 and report1738 reused. Witness1788
observed three entries (one make) in one full build; no per-arm count claim.

| Pair | Control seconds | Candidate seconds | Delta seconds | Status |
|---|---:|---:|---:|---|
| 0 | 85.520867993 | 87.887479436 | 2.3666114430000107 | complete |
| 1 | 56.759404815 | 76.480432365 | 19.721027549999995 | complete |
| 2 | 58.677037961 | 67.257876976 | 8.580839015000002 | complete |
| 3 | 70.017198412 | 57.988908768 | -12.028289643999997 | complete |
| 4 | missing | missing | missing | startup failed |

The last pair's two boots failed at QMP capabilities negotiation while pinning
vCPUs, before the workload. The queue's outer success does not mean all arms
succeeded. No replacement run is submitted.

The eight completed arms have build/ELF, client/worker, byte and finalpg_amcheck
return codes0; the four candidates are verified1/trusted0 and publish/restore1/1
with errors0. Nginx recorded8 control and15 candidate timeouts; all are retained.
Per-arm p99s and host context remain in windows.csv/result.json, without noise
exclusion. These four pairs do not supply the required five-pair verdict.

Conclusion: not kept; no full-cohort task-time claim or first kept gain.
Startup failure cause remains unresolved. The named after-withdraw snapshot
precedes outer restoration, so it does not prove post-restoration integrity.
