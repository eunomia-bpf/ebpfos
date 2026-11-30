# AOT release2294 qualification, job2515

Question: does the existing conservative release closure, rebound to the frozen AOT image, preserve published callbacks while real applications continue through rollback?

Setup: c6426300d8 AOT image, original AOT2394 filesystem package, original AOT syscall map_create holder and release2294 retained LLVM IR rebound by the existing generic binder in2514. That step regenerated only this component's BPF; the C frontend, image, kernel, Native, compiler, verifier and JIT were not rebuilt. This guest uses the original2GiB/four-vCPU/CPUs0–3,eleven30-second segments/ten policy updates,HTTP/Redis-AOF/PostgreSQL c16j4/libbpf and kept-file witness. No candidate userspace BPF FD holder.

| Observation | Result |
|---|---:|
| Functional protocol / segments / updates | pass / 11 / 10 |
| Repair actual trusted / normally verified | 1 / 0 |
| Filesystem actual trusted / normally verified | 842 / 0 |
| Entries published / restored | 800 / 800 |
| Operation maps published / restored | 36 / 36 |
| Redis checked / mismatches / client errors | 8000 / 0 / 0 |
| Builds / build,ELF,validation errors | 42 / 0 |
| Loader,build-loop,pgbench,pg_amcheck status | all0 |
| Published candidate programs present / absent at rollback | 800 / 0 |
| Unpublished candidate programs present / absent | 0 / 42 |
| Post-loader callback triples / direct kept-file joins | 101 / 100 |
| Unique same-file write-interval joins / legacy PID joins | 53 / 1 |
| Queue-call boundary joins / unreturned | 1744 / 0 |
| Release probe errors / callback probe errors | 0 / 2 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

The runtime plan's auto label did not establish static verification: the actual repair load reports trusted1/verified0. Independent before/live/rollback inventories show the installed global repair entry link and program,retained through the complete arm. The pre-completion bootstrap receipt has publication_attempted=false/linked0 while its owner remains alive; final linkage comes from the retained snapshots,not those unfinished receipt fields. Candidate presence is0 before loading,842 live,800 after rollback; all800 published candidates remain without candidate userspace PID owners. All42 unpublished candidates are absent. Exact per-program records and repair link/member/PID snapshots are retained here.

Published candidate reported JIT24205387B and memlock14647296B are separate accounting fields,not a physical RAM sum. Repair reported JIT3881B and memlock8192B are separate again. Conservative guest-lifetime retention is the intended existing2294 behavior. Physical reclamation after final object teardown and complete escaped-address coverage remain unproved.

The observer records101 complete post-loader stock queue/start/end triples. Matching queue/return calls link100 directly to the ten kept inode/device pairs. Fifty-three also occur within one same-file write interval; one has the old writer-PID/time correlation. The remaining triple is not assigned to a kept file. All1744 observed queue-call boundaries match with zero unreturned entries. The JIT constructor return probe and process_one_work entry probe still returnEINVAL; full setup,positive object observations,raw source lines and failed attempts remain retained. Probes on original Native worker names do not establish execution of the corrected private JIT worker. No panic was observed,which is not a universal safety proof.

Hostreader2516 completed0 with no requested attachment missing. Complete raw guest archive,serial,clients,transactions,host context and all segments accompany this report; queue originals remain at raw-queue-records.csv paths. This is a functional qualification,not a timing rerun or performance-gain claim. Together with Native2512 it qualifies the same conservative repair on both frozen images. Historical2472 remains its own failure record and no last-free history is invented.
