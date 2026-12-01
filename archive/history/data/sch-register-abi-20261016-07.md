# sch-register-abi-20261016-07

Recorded 2026-10-10 from `results/sch-register-abi-20261016-07`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/c-input-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/c-input-readback.md):

> Primary042d04310,raw `results/sch-register-abi-20261016-07/`. WK retains compressed28 actual verifier logs,controller logs/manifests/entries,executed reader and counts under `results/wk-sched-compiler-refresh-20261016T201949Z/sched/c-input-readback/`. This analysis and three adjacent CSVs cover that evidence. WK adds0 compiler/KVM/link/timing calls;no canonical image/IR/BTF copy.

Recorded command/input/tool observations:

- `sch-register-abi-20261016-07/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-register-abi-20261016-07/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-register-abi-20261016-07/inspect-initial-build.json.gz`: /workspaces/repository/results/sch-register-abi-20261016-07/inspect.cpp:9:250: error: member access into incomplete type 'llvm::Module'
- `sch-register-abi-20261016-07/inspect-initial-build.json.gz`: /workspaces/repository/results/sch-register-abi-20261016-07/inspect.cpp:9:287: error: member access into incomplete type 'llvm::Module'
- `sch-register-abi-20261016-07/source-members.json.gz`: [0].status=retained
- `sch-register-abi-20261016-07/source-members.json.gz`: [1].status=retained
- `sch-register-abi-20261016-07/source-members.json.gz`: [2].status=retained
- `sch-register-abi-20261016-07/c-extensions-controls/signext-63-ir.log.gz`: ret i64 %result
- `sch-register-abi-20261016-07/c-extensions-controls/result-extension-caller.log.gz`: {"argv": ["llvm-as-18", "results/sch-register-abi-20261016-07/c-extensions-controls/result-extension/caller.ll", "-o", "results/sch-register-abi-20261016-07/c-extensions-controls/result-extension/caller.bc"], "rc": 0}
- `sch-register-abi-20261016-07/packet-controls/summary.json`: unchecked_join_semantics_failed=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,434 regular files and read 2,140 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-register-abi-20261016-07/do_sched_setscheduler-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/inspect-initial-build.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/sched_setscheduler-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/sched_setscheduler_nocheck-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/sched_set_fifo_secondary-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/sched_set_fifo-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/sched_set_fifo_low-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-register-abi-20261016-07/sched_set_stop_task-inspection.json.gz: JSON parsing failed; preserved diagnostic lines only

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-register-abi-20261016-07.001.csv](sch-register-abi-20261016-07.001.csv), [sch-register-abi-20261016-07.002.csv](sch-register-abi-20261016-07.002.csv), [sch-register-abi-20261016-07.003.csv](sch-register-abi-20261016-07.003.csv), [sch-register-abi-20261016-07.004.csv](sch-register-abi-20261016-07.004.csv), [sch-register-abi-20261016-07.005.csv](sch-register-abi-20261016-07.005.csv), [sch-register-abi-20261016-07.006.csv](sch-register-abi-20261016-07.006.csv), [sch-register-abi-20261016-07.007.csv](sch-register-abi-20261016-07.007.csv).
