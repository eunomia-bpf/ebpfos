# sch-percpu-null-20261016-01

Recorded 2026-10-10 from `results/sch-percpu-null-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sch percpu null 20261016 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sch-percpu-null-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-percpu-null-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-percpu-null-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-percpu-null-20261016-01/prepared/4135/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":3,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"init_dl_entity","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":3,"native_direct_calls":4,"unresolved_calls":0}],"source_modified":false}
- `sch-percpu-null-20261016-01/prepared/4055/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":2,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"__update_load_avg_blocked_se","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":2,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `sch-percpu-null-20261016-01/scan/4254/after.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/null-kops/after.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/wait/prepared/4254/component/component-final.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/null-kops/scan-inputs/4254-after.bc"], "rc": 0}
- `sch-percpu-null-20261016-01/scan/4254/before.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/null-kops/before.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/wait/prepared/4254/component/component-final.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/null-kops/scan-inputs/4254-before.bc"], "rc": 0}
- `sch-percpu-null-20261016-01/scan/4319/after.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/null-kops/after.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/wait/prepared/4319/component/component-final.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/null-kops/scan-inputs/4319-after.bc"], "rc": 0}
- `sch-percpu-null-20261016-01/kvm/native/summary.json.gz`: cold_failures=0
- `sch-percpu-null-20261016-01/kvm/native/summary.json.gz`: errors=0
- `sch-percpu-null-20261016-01/kvm/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,032 regular files and read 1,895 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-percpu-null-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-null-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-percpu-null-20261016-01.001.csv](sch-percpu-null-20261016-01.001.csv), [sch-percpu-null-20261016-01.002.csv](sch-percpu-null-20261016-01.002.csv), [sch-percpu-null-20261016-01.003.csv](sch-percpu-null-20261016-01.003.csv), [sch-percpu-null-20261016-01.004.csv](sch-percpu-null-20261016-01.004.csv), [sch-percpu-null-20261016-01.005.csv](sch-percpu-null-20261016-01.005.csv), [sch-percpu-null-20261016-01.006.csv](sch-percpu-null-20261016-01.006.csv), [sch-percpu-null-20261016-01.007.csv](sch-percpu-null-20261016-01.007.csv).
