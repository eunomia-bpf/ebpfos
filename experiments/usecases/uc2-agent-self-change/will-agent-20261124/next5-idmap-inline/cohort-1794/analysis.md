# ID-map inline search timing cohort1794

Question: does the admitted map_id_range_up inline-search version reduce
libbpf build time under the original keep rule?
Setup: frozen c642 kernel/Native image,2048MiB4vCPU, original libbpfmake-j4
and nginx/Redis/PostgreSQL commands, five alternating pairs, one publisher
and matching build cgroups. Package1762 and report1763 reused. Both ordinary
loads verified; item19 candidate is OPEN32 with0 reported failures, which
is a report rather than full proof. Untimed witness1786 observed1194 entries
including make1 in one full build; no per-arm count or effect-size claim.

| Pair | Control seconds | Candidate seconds | Delta seconds |
|---|---:|---:|---:|
| 0 | 86.920778484 | 63.244393897 | -23.676384587 |
| 1 | 65.463567180 | 63.755258307 | -1.708308873 |
| 2 | 85.293995269 | 75.343852081 | -9.950143188 |
| 3 | 36.811857705 | 44.284546067 | +7.472688362 |
| 4 | 29.630323924 | 29.441600053 | -0.188723871 |

All10 arms completed successfully. Candidates were faster in4/5 pairs.
Median paired delta is -1.708308873s (-2.610% of median control 65.463567180s).
Under operator9b2312e512,the median paired difference below0 and the
passing integrity/publication/restoration checks mean KEEP. Mixed pair
signs do not veto it. This corrects the workstream-added rule behind the earlier
withdrawal;raw observations and host load stay unchanged. Globally the
earliest qualifying completed cohort is1623,recorded in the
[parent rejudgement](../../case2-cohort-rejudgement.json). No rerun occurs.

All build/ELF, three service client/worker, five named byte snapshots and final
pg_amcheck return codes are0. All five candidates loaded verified1/trusted0,
published/restored1/1 with publication/restoration/pipeline errors0. The named
after-withdraw snapshot precedes outer restoration; it is not post-restoration
integrity proof. Actual restoration is recorded separately by the loader.

Nginx timeouts: control8, candidate43; retained despite clientrc0.
Other recorded nginx connect/read/write/HTTP errors are0. Per-arm service p99
values are milliseconds; all client errors and raw metrics remain retained.

| Pair | Arm | nginx p99 | Redis SET p99 | Redis GET p99 | PostgreSQL p99 |
|---|---|---:|---:|---:|---:|
| 0 | image | 1080.0 | 95.679 | 187.519 | 1962.27 |
| 0 | upstream | 390.85 | 62.655 | 45.759 | 981.815 |
| 1 | upstream | 534.28 | 61.055 | 44.959 | 1062.695 |
| 1 | image | 1190.0 | 62.079 | 44.927 | 1213.728 |
| 2 | image | 938.04 | 62.239 | 44.927 | 1086.832 |
| 2 | upstream | 288.23 | 63.167 | 38.847 | 14224.991 |
| 3 | upstream | 483.86 | 42.879 | 23.967 | 539.904 |
| 3 | image | 79.85 | 43.327 | 34.175 | 302.8 |
| 4 | image | 8.6 | 16.943 | 2.751 | 79.085 |
| 4 | upstream | 9.11 | 16.287 | 8.271 | 80.058 |

Candidate pair02 PostgreSQL p99 is14224.991ms; it is retained without exclusion.
Host load/runqueue wait remain per-arm in windows.csv, including load1max112.9.
Diagnostic INFO progress queries are disclosed co-load; timed arms used no
debugger. Varying host context and a single cohort limit attribution; negative
paired medians are measured observations, not an isolated causal effect.
All prior1766/1773 failed/stopped evidence remains beside this cohort. Raw data:
`/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261126-will-next5-idmap-inline-r3`.
