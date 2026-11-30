# Kept-inode callback observations, job2507

Question: do private callbacks execute after the original loader exits, and how do their observations relate to cleanup?

Setup: frozen c6426300d8 Native image, immutable Native2470 package, 2GiB/four vCPUs on CPUs0–3; eleven30-second segments/ten policy updates with HTTP, Redis-AOF, PostgreSQL c16/j4 and libbpf builds. Existing witness retains ten file descriptors, not BPF program references, and writes after loader/controller exit. No image/component/kernel/toolchain compilation. This is an untimed diagnostic.

| Observation | Result |
|---|---:|
| Complete segments / successful updates | 11 / 10 |
| Trusted programs / normal verified | 842 / 0 |
| Entries published/restored | 800 / 800 |
| Maps published/restored | 36 / 36 |
| Redis keys / mismatches / client errors | 8000 / 0 / 0 |
| Builds / build,ELF,validation errors | 44 / 0 |
| Loader,build-loop,Pgbench,pg_amcheck status | all0 |
| Kept files / post-loader writes / bytes | 10 / 100 / 409600 |
| Post-loader completed queue/start/end triples | 100 |
| Triples correlated to a witness write | 1 |
| Missing queue/start/end pairs | 0 |
| Release probe errors / callback probe errors | 0 / 2 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

All1830 captured stock queue/start/end triples pair, with100 queued after the conservative post-loader marker upper bound843.480000s. One of those100 queues comes from witness PID21532 inside a recorded write; the other99 have different queueing PIDs. Asynchronous I/O completion can queue work in another task or interrupt context, so this trace cannot assign those99 to other applications without object fields. The100 completed triples are explicit records, not100 witness writes inferred to invoke callbacks. The common pairing implementation now serves both the standalone retirement report and this data consumer. Hostreader2508 completed0, requested attachments missing0; full guest/serial/receipt/host/application/transaction records accompany this report.

Same-boot JIT/BTF inventories identify private ext4_end_io_rsv_work as program158/address0xffffffffa056a000. Last observed callback completion is844.610063s; bpf_jit_free enters with that address at909.408379s (CPU3,PID6211,program pointer0xffffc9000550e000),64.798316s later. No callback execution after that cleanup entry and no panic is observed. Function-entry tracing does not prove physical page reclamation; trace silence does not prove exhaustive absence.

The constructor kretprobe at JIT root address0xffffffffa00489ac and the process_one_work probe returnEINVAL. __queue_work and all three address-filtered stock workqueue events enable successfully. Their full setup/errors are retained. Source ready/writes identify file inode/device pairs, but the trace's printed work IDs are hashed and the successful queue probe does not yet record inode fields. Thus time/PID correlation is weaker than a direct inode/work-pointer join; no constructor ownership or complete retirement proof is inferred.

Four rollback per-CPU snapshots have zero overrun,commit-overrun,dropped-event counters, captured around854.24s. rollback-trace-statistics.json preserves them. They cover the completed post-loader witness window, not the later909.408379s cleanup or capture end. Complete loss/escape coverage and historical2472's exact freeing journal remain open. This boot is a functional success, not a repair of2472 or a performance comparison. Next use the existing queue probe to observe the actual inode/device fields and bound the raw-pointer/stock-event association with its return event; retain the same applications and frozen settings.
