# sch-percpu-array-20261016-01

Recorded 2026-10-10 from `results/sch-percpu-array-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-runtime-progress-20261015/sch255-readback.md](../../../docs/history/wk-runs/wk-runtime-progress-20261015/sch255-readback.md):

> This is validation of ten committed CSVs, the committed writer TSV extracted as CSV, and actual255-member manifest/set containment, not an independent fresh-witness replay. Source controls. WK adds0 compiler/KVM/link/timing calls. Primary `results/sch-percpu-array-20261016-01/` retains source/compiler/products and handoff triples; compressed source tables, manifest and this reader are under `results/wk-sched-compiler-refresh-20261016T084732Z/sch255-source-checks/`. Primary analysis. Eight unavailable runqueue-source paths stay explicit obligations.

Recorded command/input/tool observations:

- `sch-percpu-array-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-percpu-array-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-percpu-array-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-percpu-array-20261016-01/prepared/4110/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":12,"functions":[{"arguments":3,"checked_loop_branches":0,"function":"account_system_index_time","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":12,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `sch-percpu-array-20261016-01/kvm/failure/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `sch-percpu-array-20261016-01/exclude-tied.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/percpu-bounds.so", "-passes=ebpfos-checked-percpu-arrays,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/tied.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/tied-after.bc"], "rc": 0}
- `sch-percpu-array-20261016-01/exclude-witness.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/percpu-bounds.so", "-passes=ebpfos-checked-percpu-arrays,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/witness.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/witness-after.bc"], "rc": 0}
- `sch-percpu-array-20261016-01/exclude-wide.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/percpu-bounds.so", "-passes=ebpfos-checked-percpu-arrays,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/wide.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/arrays/wide-after.bc"], "rc": 0}
- `sch-percpu-array-20261016-01/negative/compiled/summary.json.gz`: cold_failures=0
- `sch-percpu-array-20261016-01/negative/compiled/summary.json.gz`: errors=0
- `sch-percpu-array-20261016-01/negative/compiled/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,553 regular files and read 2,438 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-percpu-array-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-percpu-array-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-percpu-array-20261016-01.001.csv](sch-percpu-array-20261016-01.001.csv), [sch-percpu-array-20261016-01.002.csv](sch-percpu-array-20261016-01.002.csv), [sch-percpu-array-20261016-01.003.csv](sch-percpu-array-20261016-01.003.csv), [sch-percpu-array-20261016-01.004.csv](sch-percpu-array-20261016-01.004.csv), [sch-percpu-array-20261016-01.005.csv](sch-percpu-array-20261016-01.005.csv), [sch-percpu-array-20261016-01.006.csv](sch-percpu-array-20261016-01.006.csv), [sch-percpu-array-20261016-01.007.csv](sch-percpu-array-20261016-01.007.csv), [sch-percpu-array-20261016-01.008.csv](sch-percpu-array-20261016-01.008.csv), [sch-percpu-array-20261016-01.009.csv](sch-percpu-array-20261016-01.009.csv).
