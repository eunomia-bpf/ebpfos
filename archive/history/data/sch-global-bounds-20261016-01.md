# sch-global-bounds-20261016-01

Recorded 2026-10-10 from `results/sch-global-bounds-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sch global bounds 20261016 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sch-global-bounds-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-global-bounds-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-global-bounds-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-global-bounds-20261016-01/prepared/3957/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":2,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"sched_balance_trigger","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":2,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `sch-global-bounds-20261016-01/kvm/failure/kernel.log.gz`: tsc: Fast TSC calibration failed
- `sch-global-bounds-20261016-01/prepared/functions.json.gz`: [0].status=emitted
- `sch-global-bounds-20261016-01/prepared/functions.json.gz`: [0].site.status=prepared
- `sch-global-bounds-20261016-01/prepared/3957/emit.log.gz`: {"argv": ["python3", "/workspaces/repository/experiments/rt-live/component.py", "--manifest", "/workspaces/repository/.build/sch-global-bounds-20261016-01/prepared/3957/manifest.json.gz", "--units", "/workspaces/repository/.build/sch-global-bounds-20261016-01/prepared/3957", "--storage-pass", ".build/rt-scheduler-frontier-20261015-07/tools/wk-storage.so", "--publication-pass", ".build/rt-whole-scheduler-20261016-01/providers/tools/publication-current.so", "--audit-tool", ".build/rt-whole-scheduler-20261016-01/providers/tools/library-audit-dispatch", "--source-authority", "/workspaces/repository/.build/sch-global-bounds-20261016-01/p
- `sch-global-bounds-20261016-01/kvm/native/summary.json.gz`: cold_failures=0
- `sch-global-bounds-20261016-01/kvm/native/summary.json.gz`: errors=0
- `sch-global-bounds-20261016-01/kvm/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,930 regular files and read 1,042 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-global-bounds-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-global-bounds-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-global-bounds-20261016-01.001.csv](sch-global-bounds-20261016-01.001.csv), [sch-global-bounds-20261016-01.002.csv](sch-global-bounds-20261016-01.002.csv), [sch-global-bounds-20261016-01.003.csv](sch-global-bounds-20261016-01.003.csv), [sch-global-bounds-20261016-01.004.csv](sch-global-bounds-20261016-01.004.csv), [sch-global-bounds-20261016-01.005.csv](sch-global-bounds-20261016-01.005.csv).
