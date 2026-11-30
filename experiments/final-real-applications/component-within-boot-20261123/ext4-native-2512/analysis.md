# Existing release2294 with object observations, job2512

Question: does the already-compiled conservative release component preserve published callback code while the real applications and post-loader kept-file callbacks complete?

Setup: frozen c6426300d8 Native image, immutable Native2470 filesystem package, existing map_create repair and restored release2294 package. The existing bootstrap path publishes entry_alloc globally; no new retention mechanism or candidate userspace BPF FD holder is used. Two-GiB/four-vCPU guest on CPUs0–3, eleven30-second segments/ten updates, unchanged HTTP/Redis-AOF/PostgreSQL c16j4/libbpf workloads and ten-file callback witness. Only previously compiled bytes are loaded; no component, image, Native, compiler, verifier or JIT rebuild.

| Observation | Result |
|---|---:|
| Functional result / segments / updates | pass / 11 / 10 |
| Candidate trusted / normal verified | 842 / 0 |
| Entries published / restored | 800 / 800 |
| Maps published / restored | 36 / 36 |
| Redis checked / mismatches / client errors | 8000 / 0 / 0 |
| Builds / build,ELF,validation errors | 44 / 0 |
| Loader/build-loop/pgbench/pg_amcheck status | all0 |
| Published candidate programs present / absent at rollback | 800 / 0 |
| Unpublished candidate programs present / absent | 0 / 42 |
| Post-loader complete callback triples | 101 |
| Triples joined to ten kept inode/device pairs | 100 |
| Object matches inside one same-file write interval | 42 |
| Queue-call raw-pointer/stock-event joins | 1795 |
| Source writes / completed source writes | 100 / 100 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

The actual bootstrap receipt loads trusted entry_alloc program6. Its publication_attempted=false and linked_entries0 are pre-completion receipt fields while the independent owner remains alive; they are not the final link state. Before/live/rollback inventories show program6 plus global entry link1,member prog_id6,cgroup_id0,detached=false,owner image-link PID64. Repair reported JIT3881B and memlock8192B are separate fields. The program's private-worker closure is the original2294 component, not a newly produced version.

Candidate program presence is0 before loading,842 live and800 after rollback. All800 published candidate IDs remain,with zero candidate userspace PID owners at rollback. All42 unpublished IDs are absent. This is kernel-held conservative retention,not a candidate userspace FD holder. Published candidate reported JIT24217537B and memlock14647296B are distinct accounting values and must not be added as physical RAM. The counts,per-program flags/owners/bytes and complete repair snapshots are retained in native-candidate-retention.csv and native-repair-snapshots.json.

The post-loader trace has101 complete queue/start/end triples. One hundred have matching queue/return boundaries with raw work pointer,callback address,inode number and decoded device254:0 joining the ten retained files. Forty-two also lie in a unique containing write interval for that same inode/device. Two have the old PID/time correlation,which remains a separate metric. The remaining callback triple is not assigned to a kept file. Zero unreturned queue entries or unmatched/pending stock events were recorded. The constructor JIT return probe and process_one_work probe still returnEINVAL; raw setup and all positive queue/return/stock events remain preserved.

This is a new observer qualification of an existing repair,not a repeated timing cohort or a new reclamation algorithm. It supports published-code retention and kept-file callback completion after loader exit. Private corrected-worker execution is not directly traced by probes on the original Native worker names. Complete escaped-address coverage,physical reclamation after final object teardown and historical2472's exact last-free journal remain open. No panic was observed; absence of a panic is not a proof of universal safety. Segment metrics are retained without a performance-gain claim.

Hostreader2513 completed0 with no requested attachment missing. Complete guest archive,serial,transaction,clients,segments and host context accompany this report. Original queue records remain at paths listed in raw-queue-records.csv. No new check,gate or refusal was added. The original2295 record and earlier uncorrected2509 observations remain separate.
