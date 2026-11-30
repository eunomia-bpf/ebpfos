# Native callback release diagnostic, job 2498

Question: can the existing release probes connect private callback ownership to the final release journal?

Setup: frozen c6426300d8 Native image, immutable Native2470 component package, 2 GiB/four vCPUs on CPUs 0–3, eleven 30-second segments and ten policy updates; continuous HTTP/Redis-AOF, PostgreSQL and libbpf compilation. This is an untimed diagnostic.

| Observation | Result |
|---|---:|
| Functional protocol | pass |
| Segments / updates | 11 / 10 |
| Redis checked / mismatches / connection errors | 8000 / 0 / 0 |
| Builds / invalid ELF | 41 / 0 |
| Release-probe errors / release events | 5 / 0 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

Tracefs is mounted, but all five probe attempts return EINVAL. Private callback records again identify program158/BTF134/type16677/ext4_end_io_rsv_work at 0xffffffffa056a000 in live and rollback observations. This boot did not reproduce the panic. The records do not identify the failing probe stage or the last freeing event. The prior Native2472 post-rollback failure remains unresolved. The raw guest archive stays at the path in config.json; retained receipts, serial, private functions and host context accompany this report.

Conclusion: the application protocol completed; release tracing still needs diagnosis. Neither safe reclamation nor a repair of2472 follows from this pass.
