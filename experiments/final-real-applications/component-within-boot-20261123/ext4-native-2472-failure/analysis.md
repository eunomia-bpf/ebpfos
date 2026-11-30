# Native ext4 asynchronous callback after rollback, job 2472

Question: does the corrected whole Native ABI package complete the same continuous application switching and final rollback?

Setup: frozen c6426300d8 Native base, producer 2470 (692 components, 842 entry objects), immutable actual inputs retained by 2474, the same 2-GiB/four-vCPU continuous compilation/HTTP/Redis-AOF/PostgreSQL setup as AOT 2471. No frozen binary was rebuilt.

| Retained observation | Result |
|---|---|
| Segment begin/end notifications | all 11 complete |
| Policy transitions | ten segment transitions observed; final receipt unavailable |
| Bootstrap publication | serial reports linked 614 direct functions; complete table receipt unavailable |
| Rollback inventory | 334 reads / 104 errors, then guest panic |
| Worker | CPU0, PID18587, kworker/u17:1, ext4-rsv-conversion |
| Work callback / RIP | ffffffffa056a000 / ffffffffa056a001 |
| Exception and bytes | int3; surrounding instruction bytes all cc |
| Final guest archive, transaction, integrity checks | unavailable after panic |
| Host exception | Redis EOF after guest failure, not a successful result |

`panic.txt`, full serial, all retained host-client records and queue logs are beside this report. This run is a failure. Eleven segment notifications do not establish a clean rollback or completed final integrity checks, and its observations are not pooled with successful cohorts.

The actual retained component IR (`ir/647.bc.zst`, object 792/ext4_alloc_inode in the measured package) stores `@ext4_end_io_rsv_work` directly into the inode's embedded work structure. That function remains a component-private BPF subprogram, not a separately published root. `callback-ir.json` records the actual store and definition. Frozen Linux super.c initializes i_rsv_conversion_work with this callback; page-io.c defines it as the ext4 completed-I/O conversion worker. Thus a constructed inode can retain a private code pointer across later operations. The runtime workqueue callback address itself has no symbol in the serial log, so the exact subprogram-to-address join and last releasing journal are not claimed as directly captured.

The relevant frozen release path is function_entries.c:entry_release_work -> entry_all_quiescent -> entry_free -> bpf_prog_put, and operations/view code leases eventually reach bpf_entry_code_put. function_lifetime.h:ebpfos_code_quiescent waits only synchronize_rcu and synchronize_rcu_tasks. These grace periods do not account for an inode which can queue its saved callback later. The observed post-detach jump into int3-filled JIT memory, together with the constructor store, identifies an asynchronous private-callback lifetime defect as the working cause; pinpointing the exact freeing journal remains open. This is distinct from the already corrected incoming-pointer ABI issue.

No callback is silently redirected to the old image implementation; no extra FD pin, delayed-unload workaround, heap scan, call-path check or refusal is introduced. The raw Native package and all BTF are exported at ../../ext4-runtime-20261123/native-runtime-inputs-2470 for VERIFY to examine. Original captured guest inventories were not recovered after panic; host serial capture summaries do not replace them. Safe reclamation and this Native full-window completion remain open.

Configuration and data: [`configuration.json.gz`](configuration.json.gz) preserves the submitted command and resources from [`queue-request.json.gz](queue-request.json.gz). The original completion record is [`queue-receipt.json.gz](queue-receipt.json.gz); guest inputs and observations remain in the compressed files in this directory. These records belong to this directory; no current queue job was substituted and no command was rerun.
