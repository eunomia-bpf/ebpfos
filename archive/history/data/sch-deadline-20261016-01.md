# sch-deadline-20261016-01

Recorded 2026-10-10 from `results/sch-deadline-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/deadline-20261016/analysis.md](../../archive/experiments/sch-file-link/deadline-20261016/analysis.md):

> Raw: `results/sch-deadline-20261016-01/`. The retained WK checkpoint has73
> compiled deadline.c originals. All62 compiled, unlinked bodies go through
> the same existing preparation with late NULL checks;14 emit candidates,
> 4 link and10 refuse loading. Exact ABI, pointer/store, extent and lifetime
> refusals remain in the extract. No native replacement body, verifier change,
> kernel rebuild or whole-image batch is added.

Recorded command/input/tool observations:

- `sch-deadline-20261016-01/prepared/4085/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T062409Z/sched/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-deadline-20261016-01/prepared/4085/image.bc -o /workspaces/repository/.build/sch-deadline-20261016-01/prepared/4085/unit.bc
- `sch-deadline-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-deadline-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-deadline-20261016-01/prepared/4075/emit.log.gz`: RuntimeError: no closed roots remain
- `sch-deadline-20261016-01/prepared/4075/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[{"callee":"cpudl_set","function":"rq_online_dl","reason":"missing_compiled_body"},{"callee":"cpudl_clear","function":"rq_online_dl","reason":"missing_compiled_body"}],"descriptor_calls":5,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"rq_online_dl","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":5,"native_direct_calls":0,"unresolved_calls":2}],"source_modified":false}
- `sch-deadline-20261016-01/current-functions.json.gz`: [0].status=emitted
- `sch-deadline-20261016-01/current-functions.json.gz`: [0].site.status=prepared
- `sch-deadline-20261016-01/current-functions.json.gz`: [1].status=emitted
- `sch-deadline-20261016-01/kvm/native/summary.json.gz`: cold_failures=0
- `sch-deadline-20261016-01/kvm/native/summary.json.gz`: errors=0
- `sch-deadline-20261016-01/kvm/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,338 regular files and read 1,656 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-deadline-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-deadline-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-deadline-20261016-01.001.csv](sch-deadline-20261016-01.001.csv), [sch-deadline-20261016-01.002.csv](sch-deadline-20261016-01.002.csv), [sch-deadline-20261016-01.003.csv](sch-deadline-20261016-01.003.csv), [sch-deadline-20261016-01.004.csv](sch-deadline-20261016-01.004.csv), [sch-deadline-20261016-01.005.csv](sch-deadline-20261016-01.005.csv), [sch-deadline-20261016-01.006.csv](sch-deadline-20261016-01.006.csv).
