# sch-private-readers-20261016-03

Recorded 2026-10-10 from `results/sch-private-readers-20261016-03`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sch private readers 20261016 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sch-private-readers-20261016-03/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-private-readers-20261016-03/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-private-readers-20261016-03/reader-controls-initial-failure.log.gz`: AssertionError: (['/workspaces/repository/.build/sch-private-readers-20261016-03/tools/compiled-imports.final', '--link', 'results/sch-private-readers-20261016-03/reader-controls/strong/caller.bc', 'results/sch-private-readers-20261016-03/reader-controls/strong/joined.bc', 'results/sch-private-readers-20261016-03/reader-controls/strong/provider.bc'], 'compiled_c_import provider calls=1\ncompiled_import provider\n', '')
- `sch-private-readers-20261016-03/selected.json.gz`: [0].failed_subprogram=
- `sch-private-readers-20261016-03/source-members.json.gz`: [0].status=retained
- `sch-private-readers-20261016-03/source-members.json.gz`: [1].status=retained
- `sch-private-readers-20261016-03/source-members.json.gz`: [2].status=retained
- `sch-private-readers-20261016-03/final/3935/component/null-uses-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-private-readers-20261016-03/null-after.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-private-readers-20261016-03/final/3935/component/component-percpu-bounds-0.bc", "-o", "/workspaces/repository/.build/sch-private-readers-20261016-03/final/3935/component/component-null-uses-0.bc"], "rc": 0}
- `sch-private-readers-20261016-03/final/3935/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":3,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"sched_use_asym_prio","helper_calls":1,"internal_callees":[],"internal_direct_calls":0,"machine_calls":3,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `sch-private-readers-20261016-03/final/3935/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-private-readers-20261016-03/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-private-readers-20261016-03/final/3935/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-private-readers-20261016-03/final/3935/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,791 regular files and read 2,161 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-private-readers-20261016-03/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-private-readers-20261016-03/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-private-readers-20261016-03/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-private-readers-20261016-03/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-private-readers-20261016-03/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-private-readers-20261016-03/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sch-private-readers-20261016-03.001.csv](sch-private-readers-20261016-03.001.csv), [sch-private-readers-20261016-03.002.csv](sch-private-readers-20261016-03.002.csv), [sch-private-readers-20261016-03.003.csv](sch-private-readers-20261016-03.003.csv), [sch-private-readers-20261016-03.004.csv](sch-private-readers-20261016-03.004.csv), [sch-private-readers-20261016-03.005.csv](sch-private-readers-20261016-03.005.csv), [sch-private-readers-20261016-03.006.csv](sch-private-readers-20261016-03.006.csv), [sch-private-readers-20261016-03.007.csv](sch-private-readers-20261016-03.007.csv).
