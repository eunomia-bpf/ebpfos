# p-native-ops-20261014

Recorded 2026-10-10 from `results/p-native-ops-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native ops 20261014. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-ops-20261014/4385-mismatch.json.gz`: [0].mismatch=rt_sched_class/qualified.enqueue_task*/arg1*..donor* native=rcu kind=18 bytes=2368 source=task_struct bits=18944
- `p-native-ops-20261014/4385-mismatch.json.gz`: [1].mismatch=fair_sched_class/qualified.enqueue_task*/arg1*..donor* native=rcu kind=18 bytes=2368 source=task_struct bits=18944
- `p-native-ops-20261014/mismatches.json.gz`: [0].mismatch=rt_sched_class/qualified.enqueue_task*/arg1*..donor* native=rcu kind=18 bytes=2368 source=task_struct bits=18944
- `p-native-ops-20261014/14579-mismatch-final.json.gz`: [29].mismatch=proc_pid_set_timerslack_ns_operations/qualified.owner*.mkobj.kobj.kset*.uevent_ops*/qualified.filter/qualified* native= kind=13 bytes=-22 source= bits=0 source_tag=21
- `p-native-ops-20261014/12084-mismatch-final.json.gz`: [0].mismatch=special_mapping_vmops/qualified.open*/arg1*.vm_mm*..vma_writer_wait.task*/native-tag:rcu.dl.server_pick_task/qualified* native= kind=13 bytes=-22 source= bits=0 source_tag=21
- `p-native-ops-20261014/10565-mismatch-final.json.gz`: [0].mismatch=mntns_operations/qualified.get*/result*.stashed*.d_inode*.i_op*/qualified.lookup* native= kind=13 bytes=-22 source= bits=0 source_tag=21

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-ops-20261014.001.csv](p-native-ops-20261014.001.csv).
