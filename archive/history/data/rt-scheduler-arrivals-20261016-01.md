# rt-scheduler-arrivals-20261016-01

Recorded 2026-10-10 from `results/rt-scheduler-arrivals-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/arrivals-analysis.md](../../../experiments/rt-live/arrivals-analysis.md):

> Raw: `results/rt-scheduler-arrivals-20261016-01/`. Extract with
> `python3 experiments/rt-live/arrivals_review.py --run RAW --out EXTRACTS
> --native EXECUTION_VMLINUX`. This scoped step consumes nine newly admitted
> scheduler members from WK's completed032528 refresh, after excluding already
> linked names. It also tests actual old-to-optimized code replacement in one
> running guest. There is no whole-image batch, kernel rebuild, verifier change,
> budget increase or new KOperation.

Recorded command/input/tool observations:

- `rt-scheduler-arrivals-20261016-01/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-scheduler-arrivals-20261016-01/invalid-pair/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-scheduler-arrivals-20261016-01/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-scheduler-arrivals-20261016-01/failure/controller.log.gz`: libbpf: prog '__wk_load_component': BPF program load failed: -EINVAL
- `rt-scheduler-arrivals-20261016-01/failure/controller.log.gz`: libbpf: prog '__wk_load_component': failed to load: -EINVAL
- `rt-scheduler-arrivals-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-scheduler-arrivals-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-scheduler-arrivals-20261016-01/baseline.json.gz`: [1].status=emitted
- `rt-scheduler-arrivals-20261016-01/prepare/4676/component/closure-selection.json.gz`: refused[0].dependencies[0].reason=missing_compiled_body
- `rt-scheduler-arrivals-20261016-01/prepare/4676/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[{"callee":"account_system_time","function":"account_process_tick","reason":"missing_compiled_body"}],"descriptor_calls":5,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"account_process_tick","helper_calls":1,"internal_callees":[],"internal_direct_calls":0,"machine_calls":5,"native_direct_calls":0,"unresolved_calls":1}],"source_modified":false}
- `rt-scheduler-arrivals-20261016-01/prepare/4676/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/arrivals/units/4676/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/arrivals/units/4676/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,736 regular files and read 1,365 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-scheduler-arrivals-20261016-01/controller-build.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-scheduler-arrivals-20261016-01/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-scheduler-arrivals-20261016-01/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-scheduler-arrivals-20261016-01/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-scheduler-arrivals-20261016-01/invalid-pair/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-scheduler-arrivals-20261016-01/invalid-pair/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-scheduler-arrivals-20261016-01/invalid-pair/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-scheduler-arrivals-20261016-01/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-scheduler-arrivals-20261016-01.001.csv](rt-scheduler-arrivals-20261016-01.001.csv), [rt-scheduler-arrivals-20261016-01.002.csv](rt-scheduler-arrivals-20261016-01.002.csv), [rt-scheduler-arrivals-20261016-01.003.csv](rt-scheduler-arrivals-20261016-01.003.csv), [rt-scheduler-arrivals-20261016-01.004.csv](rt-scheduler-arrivals-20261016-01.004.csv), [rt-scheduler-arrivals-20261016-01.005.csv](rt-scheduler-arrivals-20261016-01.005.csv), [rt-scheduler-arrivals-20261016-01.006.csv](rt-scheduler-arrivals-20261016-01.006.csv), [rt-scheduler-arrivals-20261016-01.007.csv](rt-scheduler-arrivals-20261016-01.007.csv), [rt-scheduler-arrivals-20261016-01.008.csv](rt-scheduler-arrivals-20261016-01.008.csv).
